"""
gate/http_classify.py -- read-only POST /gate/classify for the Signal inbox router (BONE-43).

The router asks this endpoint whether an unquoted message, inside the 30-minute
window after an assistant ping, is farm work (routing rule 4 of the
signal-inbox-router design).

READ-ONLY: shadow mode sends real traffic here. Nothing reachable from this module
writes a row, sends a Signal message, or applies a snooze. The only pool access is
two SELECT helpers (find_active_drafts_for_sender, select_recent_outbound_by_recipient);
the snooze "claim" is the pure parser, never the apply path.

The snooze parser is injected (`parse_snooze`) because gate/ is a Foray package,
barred from the chamber package (FND-05 seam). boot.py passes chamber.snooze.parse_snooze_command.

Logging: one line per request, masked sender + gate result. Never the text.
"""

from __future__ import annotations

import asyncio
import json
import logging
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from farm_agent.capture.capture_history import select_recent_outbound_by_recipient
from farm_agent.confirm.confirm_repo import find_active_drafts_for_sender
from farm_agent.tenancy.tenant import mask_number

logger = logging.getLogger(__name__)

_WINDOW_MS = 30 * 60 * 1000


async def claim_or_classify(body: dict, *, gate, pool, now_ms: int, parse_snooze) -> dict:
    """Return {"farm": bool, "gate": str} for one router request. Lookups only.

    parse_snooze: pure parser with chamber.snooze.parse_snooze_command's contract.
    """
    source = body["source"]
    text = body.get("text") or ""

    snooze = parse_snooze(text, now_ms)
    if snooze.get("ok") or snooze.get("reply"):
        return {"farm": True, "gate": "claimed_snooze"}

    if await find_active_drafts_for_sender(pool, source):
        return {"farm": True, "gate": "claimed_draft"}

    env_ctx = {
        "text": text,
        "transcript": None,
        "attachmentCount": int(body.get("attachmentCount") or 0),
    }
    recent_out = await select_recent_outbound_by_recipient(pool, source, now_ms - _WINDOW_MS)
    last_bot = recent_out[-1] if recent_out else None
    result = await gate["classify"](
        env_ctx, last_bot, now_ms, ping_window=bool(body.get("ping_window"))
    )
    return {"farm": bool(result.get("allow_extract", True)), "gate": str(result.get("gate"))}


def start_classify_server(
    loop: asyncio.AbstractEventLoop,
    handler,
    bind: str = "0.0.0.0:8090",
    *,
    timeout: float = 2.5,
) -> ThreadingHTTPServer:
    """Serve POST /gate/classify in a daemon thread; `handler(body)` runs on `loop`.

    Timeout or handler error -> 500 (the router then treats the message as farm).
    """

    class _Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):  # noqa: A002 -- one line per request is ours
            pass

        def _reply(self, status: int, payload: dict | None = None) -> None:
            data = json.dumps(payload or {}).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_POST(self):  # noqa: N802
            if self.path != "/gate/classify":
                self._reply(404)
                return
            try:
                length = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(length))
                if not isinstance(body, dict) or not isinstance(body.get("source"), str) \
                        or not body["source"]:
                    raise ValueError("missing source")
            except ValueError:  # includes JSONDecodeError
                logger.info("[gate-http] status=400")
                self._reply(400, {"error": "bad request"})
                return

            sender = mask_number(body["source"])
            fut = asyncio.run_coroutine_threadsafe(handler(body), loop)
            try:
                result = fut.result(timeout=timeout)
            except Exception as exc:  # noqa: BLE001 -- timeout or handler error
                fut.cancel()
                logger.warning(
                    "[gate-http] status=500 sender=%s err=%s", sender, type(exc).__name__
                )
                self._reply(500, {"error": "classify failed"})
                return
            logger.info(
                "[gate-http] sender=%s gate=%s farm=%s", sender, result["gate"], result["farm"]
            )
            self._reply(200, result)

    host, port = bind.rsplit(":", 1)
    server = ThreadingHTTPServer((host, int(port)), _Handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, name="gate-http", daemon=True).start()
    return server
