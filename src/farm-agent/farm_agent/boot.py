"""
farm_agent/boot.py -- single asyncio entrypoint (FND-01).

This is the ONLY module allowed to import across Foray package boundaries.
All other packages import only within their own package or from packages
lower in the dependency graph (D-03 / FND-05).

Boot sequence:
  1. Configure structured logging
  2. Load TenantConfig from env (tenancy.load)
  3. Open the psycopg3 async pool (persistence.build_pool)
  4. Run idempotent migrations (persistence.run_migrations)
  5. Build httpx.AsyncClient + SignalClient + transcribe_client + capture pipeline
  6. Start ReceiveLoop (dispatch=pipeline["handle"]) -- exactly ONE poller (T-58-03-05/A3)
  7. Start asyncio retention task (retention_loop)
  8. Log "boot complete in %.2fs" + "capture pipeline live"
  9. Idle on asyncio.Event waiting for SIGTERM / SIGINT
 10. Graceful shutdown: stop loop, cancel retention, close http + pool

T-56-06-01 (Information Disclosure): this module NEVER logs the config
object or any field that could contain a secret value. Only the elapsed
time and module-level lifecycle messages are emitted.
T-58-03-05: exactly ONE ReceiveLoop started on the farmer account (A3 dual-poller guard).
"""

import asyncio
import logging
import os
import signal
import time

import anthropic
import httpx

from farm_agent.farmos.farm_time import configure as configure_farm_timezone
from farm_agent.tenancy.tenant import load as load_config
from farm_agent.persistence.pool import build_pool
from farm_agent.persistence.migrations import run_migrations
from farm_agent.persistence import outbound_repo
from farm_agent.signal_io.client import SignalClient
from farm_agent.signal_io.receive_loop import ReceiveLoop
from farm_agent.capture.transcribe_client import create_transcribe_client
from farm_agent.capture.pipeline import create_capture_pipeline
from farm_agent.capture.retention import retention_loop
from farm_agent.confirm.watchdog import confirm_watchdog_loop
from farm_agent.confirm.reply_router import create_confirm_reply_router
from farm_agent.farmos.client import create_farmos_client
from farm_agent.farmos.commit_watchdog import commit_watchdog_loop
from farm_agent.gate import create_event_gate
from farm_agent.gate.classifier import create_haiku_classifier
from farm_agent.gate.http_classify import claim_or_classify, start_classify_server
from farm_agent.extraction.extractor import create_extractor
from farm_agent.extraction.outbound import create_outbound_dispatcher
from farm_agent.extraction.pipeline import create_extraction_pipeline
from farm_agent.extraction import preview_builder as extraction_preview_builder
from farm_agent.chamber.config import load as load_chamber_config
from farm_agent.chamber.service import ChamberService, make_composite_dispatch
from farm_agent.chamber.snooze import parse_snooze_command

log = logging.getLogger(__name__)


async def main() -> None:
    """Wire the daemon: config -> pool -> migrations -> capture pipeline -> idle on SIGTERM.

    Designed to be called from __main__.py via asyncio.run(main()).
    Also used directly in tests (the test cancels the task after boot completes).
    """
    t0 = time.monotonic()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(name)s %(levelname)s %(message)s",
    )

    # FND-02: tenancy.load is the sole env reader; config object is NEVER logged.
    config = load_config(os.environ)

    # MUSHY-94: the commit path measures a farm day in this zone. Set before any
    # component that can build or render a log timestamp exists.
    configure_farm_timezone(config.farm_timezone)

    # Phase 63: chamber (mushy-private) config composes the Foray TenantConfig (D-02).
    # T-56-06-01: never logged.
    chamber_config = load_chamber_config(os.environ, tenant_config=config)

    # FND-03: open the shared async pool.
    pool = await build_pool(config)

    # FND-03: run idempotent additive-only migrations.
    await run_migrations(pool)

    # Phase 58: build HTTP client + signal client + transcribe client + capture pipeline.
    # T-58-03-05 / A3: exactly ONE ReceiveLoop is started on the farmer account.
    http = httpx.AsyncClient()
    # Phase 63 / Pitfall 9: the outbound cap now lives on ChamberConfig (D-03), so
    # boot supplies it through the hook. SignalClient's own constant is only a floor.
    # MUSHY-90: outbound_repo + pool are what arm the persist hook in
    # SignalClient.send(). Without them every send writes no signal_outbound row,
    # silently, and confirm_repo.find_draft_by_quoted_msg_ts has nothing to join
    # against -- so a quoted reply cannot be pinned to the draft it answers.
    signal_client = SignalClient(
        config=config,
        http=http,
        outbound_repo=outbound_repo,
        pool=pool,
        get_max_sends_per_hour=lambda: chamber_config.max_sends_per_hour,
    )
    transcribe_client = create_transcribe_client(config.whisper_url, http)

    # Phase 59: shared AsyncAnthropic singleton + event-gate (one per daemon lifetime).
    # T-56-06-01: api_key flows only into the constructor and is NEVER logged.
    anthropic_client = anthropic.AsyncAnthropic(
        api_key=config.anthropic_api_key,
        max_retries=2,
    )
    gate = create_event_gate(
        haiku_classifier=create_haiku_classifier(client=anthropic_client),
        log=log,
    )

    # Phase 60: shared AsyncAnthropic singleton reused -- no second client constructed.
    # T-56-06-01: api_key stays in the one constructor above; never referenced here.
    extractor = create_extractor(client=anthropic_client)

    # MUSHY-76 (task 9): the extraction outbound dispatcher and pipeline were never
    # constructed here -- create_capture_pipeline's extractor kwarg was accepted and
    # dropped, so no draft was ever created and no confirm prompt was ever sent. This
    # wires the real pipeline (and the outbound dispatcher it shares with the confirm
    # reply router's starting-SEQ ask-back) into both call sites.
    extraction_outbound = create_outbound_dispatcher(
        signal_client=signal_client,
        config=config,
        preview_builder=extraction_preview_builder,
        operator_recipient=config.signal_recipient,
        log=log,
        # MUSHY-91: lets the dispatcher see what it last sent for a draft, so an
        # identical message is not sent twice. Reads the rows MUSHY-90 armed.
        get_last_sent_body=lambda draft_id: outbound_repo.last_body_for_draft(pool, draft_id),
    )
    # MUSHY-86: built here rather than at the commit watchdog below, because the
    # extraction pipeline needs it too -- a proposed asset ref is checked against
    # farmOS before the confirm prompt is built, not after the farmer says YES.
    # One client, shared by both.
    farmos_client = None
    if config.farmos_integration:
        farmos_client = create_farmos_client(
            config.farmos_url, config.farmos_username, config.farmos_password, http
        )

    extraction_pipeline = create_extraction_pipeline(
        pool=pool, extractor=extractor, config=config,
        outbound_dispatcher=extraction_outbound,
        log=log,
        farmos_client=farmos_client,
    )

    pipeline = create_capture_pipeline(
        pool, signal_client, transcribe_client, config,
        gate=gate, extraction_pipeline=extraction_pipeline,
    )

    # MUSHY-76 (task 8c): route_confirm_reply had no caller anywhere in
    # farm_agent, so the daemon created drafts, prompted the farmer, and then
    # ignored every YES/NO/EDIT -- every draft expired unacked. This router is
    # the missing routing layer between snooze and capture (matches Node
    # receive-loop.js ordering: snooze, then confirm, then capture).
    confirm_router = create_confirm_reply_router(
        pool=pool,
        signal_client=signal_client,
        config=config,
        capture_pipeline=pipeline,
        extractor=extractor,
        outbound_dispatcher=extraction_outbound,
        log=log,
    )

    async def _handle_with_confirm(env, ctx=None):
        if await confirm_router["try_route"](env):
            return None
        return await pipeline["handle"](env)

    # Phase 63 / D-05: chamber reuses the ONE SignalClient and the ONE ReceiveLoop.
    # A second poller on the same Signal number would silently eat inbound messages.
    # MUSHY-98: let the chamber service see whether today's heartbeat already
    # went out, so a redeploy after the heartbeat hour does not send a second.
    async def _last_heartbeat_day():
        return await outbound_repo.last_heartbeat_day(pool, chamber_config.timezone)

    chamber_service = ChamberService(
        config=chamber_config, signal_client=signal_client, http=http, log=log,
        last_sent_day=_last_heartbeat_day,
    )
    chamber_dispatch = make_composite_dispatch(
        chamber_service=chamber_service,
        pipeline_handle=_handle_with_confirm,
        signal_client=signal_client,
        config=chamber_config,
    )

    # Start the inbound drain (Phase 57 deferred -- now live).
    # T-58-03-05: only one ReceiveLoop constructed and started here.
    receive_loop = ReceiveLoop(signal_client, dispatch=chamber_dispatch, config=config)
    await receive_loop.start()

    # BONE-43: read-only POST /gate/classify for the Signal inbox router. A bind
    # failure must not take capture down: the router treats an unreachable gate
    # as farm, which is today's behavior.
    async def _gate_http_handler(body):
        return await claim_or_classify(
            body, gate=gate, pool=pool, now_ms=int(time.time() * 1000),
            parse_snooze=parse_snooze_command,
        )

    try:
        gate_http = start_classify_server(
            asyncio.get_running_loop(), _gate_http_handler, bind=config.gate_http_bind
        )
    except OSError as exc:
        log.warning("gate http server not started: %s", exc)
        gate_http = None

    # Phase 63: chamber background tasks (ws reconnect + heartbeat + eval tick).
    await chamber_service.start()

    # Start daily retention task.
    retention_task = asyncio.create_task(retention_loop(pool, config))

    # Start confirm-loop watchdog task (nudge / expire awaiting_farmer drafts).
    confirm_task = asyncio.create_task(confirm_watchdog_loop(pool, signal_client, config))

    # Start commit watchdog task only when farmOS integration is enabled (T-62-32).
    # T-56-06-01: farmos_url, username, password are NEVER logged here.
    commit_watchdog_task = None
    if config.farmos_integration:
        # MUSHY-38: the commit drain MUST get the shared SignalClient. Its three
        # terminal outcomes (committed / commit_failed / fidelity hold) all happen
        # long after the farmer's YES was acked, so without a client every one of
        # them is silent and a failed write reads as a success to the farmer.
        # Reuses the one SignalClient (D-05) -- no second client is constructed.
        commit_watchdog_task = asyncio.create_task(
            commit_watchdog_loop(pool, farmos_client, config, signal_client=signal_client)
        )

    elapsed = time.monotonic() - t0
    # T-56-06-01: only elapsed time is logged -- no config fields, no secrets.
    log.info("boot complete in %.2fs", elapsed)
    # T-56-06-01: no config fields logged here (whisper_url etc. excluded).
    log.info("capture pipeline live")
    log.info("extraction pipeline live")
    # T-56-06-01: lifecycle-only -- no chamber config fields logged.
    log.info("chamber alerter live")

    # Idle until SIGTERM or SIGINT.
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, stop.set)

    await stop.wait()

    # Graceful shutdown: stop receive loop, cancel retention + confirm tasks, close http + pool.
    await receive_loop.stop()
    # Phase 63: the service owns cancelling its own tasks, keeping this block flat.
    await chamber_service.stop()
    retention_task.cancel()
    try:
        await retention_task
    except asyncio.CancelledError:
        pass
    confirm_task.cancel()
    try:
        await confirm_task
    except asyncio.CancelledError:
        pass
    if commit_watchdog_task is not None:
        commit_watchdog_task.cancel()
        try:
            await commit_watchdog_task
        except asyncio.CancelledError:
            pass
    if gate_http is not None:
        gate_http.shutdown()
        gate_http.server_close()
    await anthropic_client.close()
    await http.aclose()
    await pool.close()
