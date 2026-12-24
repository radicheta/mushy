---
gsd_state_version: 1.0
milestone: none
milestone_name: no numbered milestone; work runs ticket by ticket in Plane (MUSHY-*)
status: ticket-driven
last_updated: "2026-12-24T14:20:00.000Z"
last_activity: 2026-12-24 -- triage; MUSHY-175 parents and MUSHY-191 replies deployed; 2026-11-27 -- triage: nightly fc-core restarts traced to needrestart and stopped (MUSHY-183); 2026-11-26 -- follow-up triage: states cleaned (43, 85, 168 to Backlog), live compose edits committed; 2026-11-25 full triage of all 87 open tickets
# 999.33 (digital twin / steady hold) was the "current milestone" here from
# 2026-07-27 until this update. Its last commit is 2026-09-03 (MUSHY-154);
# fruiting has run on a plain 95% band since 2026-11-11 (MUSHY-185).
# v1.12 is NOT paused. It cut over to production on 2026-08-18 and the Python
# agent has served Signal alone since. The old `paused_progress: 74%` block was
# a 2026-08-17 snapshot that outlived its facts: it called the milestone
# "paused mid-Phase-63" when Phase 63 had finished on 2026-07-25 (8/8 plans),
# and it counted Phases 64-65 as outstanding when both were CANCELLED on
# 2026-08-19 as overtaken by the cutover (MUSHY-3/4/5).
prior_milestone: v1.12
prior_milestone_name: Farm-Agent Python Port
prior_milestone_status: in production since 2026-08-18 (improvised cutover, no formal milestone audit)
prior_milestone_progress:
  phases_attempted: 9        # 56, 57, 58, 59, 60, 61, 62, 63, 64.1
  phases_complete: 9
  phases_cancelled: 2        # 64 parity gate, 65 cutover runbook -- decided against, not outstanding
  plans_complete: 45         # SUMMARY count across 56-63: 6+4+4+4+4+3+12+8
---

# Project State

> **Tracking note.** Work moved to Plane (MUSHY-*) as the primary tracker on
> 2026-06-28. This file is the narrative record; the ticket thread is
> authoritative for status. The audit's finding that the status-summary layer
> (this file, ROADMAP tables, MILESTONES.md, HANDOVER.md) is untrustworthy while
> the phase-level paper trail is fine still applies to everything below the
> current-state section.

## Current State (2026-12-24)

**2026-12-24.** MUSHY-175 (single-block seedings keep their parent, sessions commit whole) and
MUSHY-191 (free-form replies get an answer) merged as `f83e2b72` and live in `alerter-py`. Neither has
been through a real Signal conversation yet, so both tickets are open.

- **fc1 is down** (MUSHY-201, urgent): no T/RH/CO2 since 2026-12-07, both sensors believed dead, humidifier
  on a manual timer. Next: a working SHT30. Its offline alarms are muted; the farm-watchdog half of
  the mute still needs Santi's sudo to install.
- MUSHY-160: the 2026-12-11 to 12-20 whisper outage was a manual `docker stop` (VRAM for a game), never undone.
  `whisper-guard` (user timer on elder-plops) now starts or restarts it. Its lost-GPU branch is unseen on a real loss.
- MUSHY-167: a confirmed harvest saves with or without a block, and no batch id is asked for. Deployed 2026-12-24,
  not yet seen on a real harvest. About 20 harvest reports since late May never reached farmOS; backfill not started.
- MUSHY-201: the SHT30 tested on 12-18 was the original. Next is a NEW one; the 3B+'s I2C port is not cleared.
- MUSHY-200 closed, MUSHY-140 cancelled. MUSHY-35: Santi will rotate the `mossrock-lab` password at AP power-on.
- Corrections to saved entries land in `signal_draft_event` (`post_save_correction`); nothing alerts on them.

## State on 2026-11-27

**2026-11-27 triage.** Plane unchanged except MUSHY-120 closed (side branches). The nightly
"Controller restarted" pages (about 04:00 UYT, 11-25 to 11-27) were unattended-upgrades + needrestart
auto-restarting `fc-core`. A needrestart override now blocks that, shipped from `scripts/pi-deploy` and
installed on fc1 (main `e3e74369`, fc1/prod `0c62a614`, MUSHY-183). The first quiet night is unverified.
fc1's checkout had a hand-copied `fc_config.yaml` that kept `fc-update` from syncing; it is clean now.
BONE-43 signal router is live in shadow mode; `alerter-py` reads `/v1/receive` through it.

**No numbered milestone is active.** Since about 2026-09 the work has run ticket by
ticket in Plane. This file and ROADMAP.md stopped being updated on 2026-08-30;
everything from then until now lives only in tickets and git. For status, read Plane.

**Dormant: 999.33, the digital twin and steady-hold control arc.** Last commit
2026-09-03 (MUSHY-154, Irma). About 26 tickets stay open in Backlog (56, 61-63,
65, 67-72, 74, 114, 125, 135, 137, 138, 146-149, 151-155). Fruiting now holds a
plain band centred on 95% (MUSHY-185, set live 2026-11-11). Its open tickets
are parked under MUSHY-197 (created 2026-11-26), which says when to pick them back up.
MUSHY-138 carries a standing "do not push" (see project memory).

**Landed since 2026-08-30 (main):**

- MUSHY-150: chamber model structure chosen by held-out replay (closed 2026-09-03).
- MUSHY-157 / 159: alerts only for actionable outages, and a controller restart
  detector (deployed 2026-09-06; 159 closed 2026-11-26).
- MUSHY-162: gate / extractor fixes after the Anthropic credit outages (still open).
- MUSHY-168 / 170: FC-2 weather-driven sprinkler software, plus the bridge DDS peer
  list in the repo. FC-2 runs in sim mode; the hardware is MUSHY-172.
- MUSHY-179 / 182: Mission Control UYT time picker; year-long history read from an
  hourly continuous aggregate.
- MUSHY-186 / 188 / 192: timelapse burn-in bar, local lit-only days, and the daily
  cumulative 5 s recap on Signal (runs every evening at 20:30 UYT since 2026-11-17).

**Unmerged branches (2026-11-25):** `mushy-171-manual-button` (3 ahead),
`mushy-175-inoc-commit` (2), `mushy-178` (2), `bone-43-signal-router` (6, built
not deployed). `mushy-179-*` and `mushy-182-*` are deleted. `origin/fc1/prod-rollback-2026-08-29`
is still on the remote.

**Top of the queue (after the 2026-11-25 triage):** MUSHY-35 (rotate the leaked
WiFi PSK and OpenVPN key), MUSHY-175 (inoc sessions reach farmOS whole; children
161, 165, 166), MUSHY-173/174 (SCD41 drops off I2C; flapping pages),
MUSHY-167 (confirmed harvests save to farmOS). MUSHY-168 went back to Backlog on
2026-11-26: its software is done, and the rest is blocked by the hardware ticket 172.

**State hygiene (2026-11-26).** Todo now holds only work that is next: 35 and 189.
MUSHY-43 and 85 went back to Backlog after months untouched in Todo. MUSHY-185 is closed,
and the repo `fc_config.yaml` matches the live 0.95 / 0.935 / 0.965 band (`52868513`).

**Live config now in git (`2778e22f`):** signal-cli `/tmp` on tmpfs (about 20 GB/h of
JNI unpacks kept off md0, live since 2026-11-15) and alerter-py `host.docker.internal`
pinned to 172.17.0.1 (Docker 29 `host-gateway` writes "invalid IP" on recreate).
Tickets: MUSHY-198 (tmpfs, Done) and MUSHY-199 (permanent daemon.json fix, Backlog).

## Current State (2026-08-17, historical)

**Two active lines.** The FC-1 control arc -- the digital twin (MUSHY-52) and the
steady-hold investigation (MUSHY-56) -- carried every commit from 2026-07-27 to
2026-08-17. Since the 2026-08-18 cutover the farm agent has been the busier of
the two: MUSHY-83/88/89/90/91/92/94/95/97/98/75/99/87/86 all landed after it.

**v1.12 is not paused; it is in production.** The cutover ran on 2026-08-18 --
improvised in about 12 minutes, not executed from the Phase 65 runbook -- and
`alerter-py` has served Signal alone since. Node is retired. Phases 64 (parity
gate) and 65 (cutover runbook) were CANCELLED on 2026-08-19 as overtaken:
scoring parity against a stack nobody runs answers no live question. There is no
milestone audit for v1.12, so it is delivered rather than formally closed.

**Landed on main (merge `c7fd8d4`, 2026-08-09):**

- **MUSHY-60 — chamber model as an absolute-moisture balance.** Q and F
  identified from recorded telemetry; psychrometrics carry bridge parity.
- **MUSHY-59 — control law validated against recorded `fc.pid_output`** at
  RMSE 0.0029. This is what makes the plant-model numbers interpretable: the
  controller is pinned to reality, so residual error is plant error.
- **MUSHY-57 — duty bias can never prevent the humidifier turning off**
  (`duty_bias_factor` fades the feedforward to 0 at `band_high`).
- **MUSHY-64 — ambient weather fixture** as offline ground truth.
- The quadratic feather moved out of the controller tick loop into
  `fc_core.control_kernel.project_error_pct`, so the simulator and the live
  controller run the SAME arithmetic. Do not re-inline it.

**Where the twin actually stands** (999.33-08, free-running 24h driven replay of
2026-08-08): RMSE 4.58 RH points, mean level within +0.49 pp, total water
delivered within 1.16x — but amplitude over-swings by ~4x (predicted span 22.6 pp
vs recorded 5.35 pp). The control law is exact; the plant model is roughly right
on the mass balance and wrong on the dynamics. Open plant-model gaps are
ticketed: MUSHY-72 (ventilation, currently lumped into the leak coefficient),
MUSHY-68 (substrate as a moisture reservoir), MUSHY-69 (summer solar gain),
MUSHY-61 (held-out rainy/clear day validation).

**FC-1 is BACK ONLINE** as of 2026-08-18 (verified ~01:05 UTC). Reachable on
both LAN and wg0, `uptime` reports 6 days — so it never rebooted, and the
2026-08-16 07:45 UTC outage was a WAN drop, not a host failure. All 18 topics
are publishing; live readings are RH 96.7% and 9.09 °C. This matches the known
"WAN drops when the door is closed + rain" pattern: offline did not mean
uncontrolled.

Note for whoever looks next: RH 96.7% sits ~5 points above the fruiting band
high (`fc1/prod` runs target 0.90, band [0.885, 0.915]), and 9.09 °C is cold.
Worth a look at whether that is the post-outage recovery transient or a real
hold failure. Not investigated here.

The prior state of this note, for the record: unreachable on both LAN and wg0,
all telemetry topics dark, last RH 95.3%, with the alerter correctly sending
hourly CRITICAL "chamber uncontrolled" alerts to the farmer since 18:53 on
2026-08-16.

**`fc1/prod` is 113 commits BEHIND main.** The drift that MUSHY-37 described has
reversed: the prod calibration is now fully on main (verified by `git cherry` and
an empty config diff), so a deploy no longer reverts the feather. But a
catch-up deploy would now carry the whole MUSHY-56/60 stack onto the live
chamber, including `humidifier_duty_bias` (default 0.0, inert until set). That
deploy is MUSHY-65's supervised live trial, not a routine sync.

**Fixed 2026-08-17 (merge `5859911`):** MUSHY-34, the runtime-overlay int/double
reboot landmine. `renderOverlay` now forces a decimal on integral doubles.
**Committed but NOT deployed** — the running bridge container still has the old
serializer until `docker compose up -d --build bridge`.

## Phase 63 Execution (2026-07-25) — 8/8 PLANS SHIPPED — COMPLETE

Branch `feat/phase-63-chamber-alerter`, 27 commits since the plan-rewrite pointer
`1246faf`, tree clean. Full suite
**842 passed / 36 skipped / 0 failed**; `lint-imports` 1 kept 0 broken and now
NON-VACUOUS (`farm_agent/chamber/` exists, so the Plan 01 seam contract finally
has a real target). Every plan has a `63-NN-SUMMARY.md`.

The chamber alerter is ported: config, 5 detectors, snooze grammar, message
formatting (CHM-02 TZ fix), heartbeat, WS client, the FSM, and boot wiring on the
single shared SignalClient/ReceiveLoop (D-05).

**OPEN — needs Don Santiago:**

1. ~~**Plan 02 Task 1 human gate not signed off.**~~ **CLOSED 2026-07-26** — operator
   approved `websockets` 16.1.1 + `tzdata` **2026.3**. Re-verified live against the
   PyPI JSON API before sign-off, and the `uv.lock` sdist sha256 for each locked
   version was confirmed to match PyPI's own digest (a check the execution run did
   not do). `tzdata` was bumped 2026.2 → 2026.3 at sign-off, after a byte-diff of
   both sdists proved `America/Montevideo` IDENTICAL across the releases (only
   Casablanca/El_Aaiun, the Mountain-time zones, leapseconds and the index tabs
   differ). Suite unchanged at 842/36/0. See `63-02-SUMMARY.md`.
2. **4 Phase-64 delta CANDIDATES** reproduced-not-fixed, listed in
   `63-07-SUMMARY.md`. The heartbeat `>=` vs `==` one is a real silent-failure
   path (a restart after `heartbeat_hour` burns the day). → **MUSHY-44**
3. **`63-RESEARCH.md` Pitfall 3 is factually wrong** about the tick/pi call site
   and should be corrected before Phase 64 plans against it. (Corrected on-branch
   in `44cab25`; noted on **MUSHY-3** so Phase 64 does not re-derive from the old text.)
4. **3 pre-existing DB-test failures** surfaced (unrelated to 63, verified by
   stashing). They are invisible in CI because those tests skip without a DB.
   See `63-08-SUMMARY.md`. → **MUSHY-47**
5. **Manual leg outstanding:** live pi-offline Signal alert to f1 on fc-core stop.
   → tracked on **MUSHY-3** (it is the phase's stated Done condition).
6. Phase not yet run through verify-work / code-review. → **MUSHY-49**

> **⚠ Phase 62 planning override (2026-06-28):** decision-coverage gate reported 0/7 (false-negative — D-ids cited in plan bodies/actions, not in `must_haves` blocks). Operator chose "Proceed anyway"; plan-checker independently verified Dimension 7 (Context Compliance) as Full coverage for D-01..D-08. verify-phase should confirm decision implementation directly, not rely on the gate.

## Project Reference

See: .planning/PROJECT.md (updated 2026-05-08)

**Core value:** A working, production-ready humidity control loop that's better than the current timer solution and ready to ship to growers.
**Current focus:** FC-1 steady humidity hold (999.33 / MUSHY-56) and post-cutover farm-agent defects. Phase 63 completed 2026-07-25; the chamber alerter is live (MUSHY-97).

> **⚡ 2026-06-22 PRIORITY NOTE — Phase 999.33 (Digital Twin / chamber sim) BUMPED (farmer-requested):** "the more we deal with this the more we want the digital twin." Do lightweight Python ODE — shape (a) — before the next live control-tuning round. Driver: today's blind live-chamber feather calibration (humidifier feather + Mode C reserve, commit `30534ff` on `fc1/prod`) shipped a setpoint bug live + left a stack of experiments blocked on live-chamber exposure (slew limiter, temp feedforward, halve `decay_tau`, re-anchor feather on band_low). See ROADMAP §999.33 + memory `project_humidifier_feather_deployed_2026_06_22`. Promote via `gsd-review-backlog` / `gsd-plan-phase 999.33` when ready.

## Phase 57 Closeout (2026-06-21) — COMPLETE; 2nd phase of v1.12 done

4/4 plans executed. 57-04 live-fire PASSED against `signal-cli-rest-api:0.200-dev`:
SC#1 (non-null bigint `signal_msg_ts` round-trip) + SC#3 (native quote bubble, operator-confirmed).

**Live-fire caught a real bug** (the gate working as intended,
[[feedback_unit_tests_dont_catch_wiring]]): the ported `SignalClient` sent a nested
`quote:{...}` object; the live 0.200-dev `/v2/send` takes FLAT `quote_timestamp`/
`quote_author`/`quote_message`. Nested shape silently dropped (201, no bubble). Fixed
`client.py` to flat fields + updated tests (22 green). Was RESEARCH A2 (0.14.2->0.200 drift).

**New finding (backlogged, Node side):** live Node `alerter` shares the same 0.200-dev
container and builds the same nested `quote` (`src/agents/alerter/src/signal.js:118-131`)
-> Phase-50 quote-threading likely silently broken in prod. See `.planning/todos/`.

## Phase 56 Closeout (2026-06-15) — COMPLETE; first phase of v1.12 done

**Status:** Ready to execute

6/6 plans executed and summarized. VERIFICATION.md: all five requirements
(FND-01..05) VERIFIED. Code review (56-REVIEW.md) raised 9 findings; all 9 fixed
and committed (56-REVIEW-FIX.md, commits through `0024bb0`). 45 tests pass with
the test DB on :5434. Tree clean.

**Non-blocking carry-forward (production-readiness only, not gating Phase 57):**

- **Human verify:** full `alerter-py` boot on the elder-plops host (`docker compose
  up alerter-py --build`, watch for "boot complete in X.XXs"). The automated proxy
  `test_boot_completes_in_5s` PASSES against ephemeral Postgres; the host-env check
  is for prod readiness only (56-VERIFICATION.md "Human Verification Required").

- **SC3 wording:** resolved — ROADMAP SC3 already reads `uv run pytest tests/`
  (not `tests/unit/`); the verifier's flagged "gap" was against the older
  VALIDATION.md spec and is moot. No action needed.

**Closeout housekeeping (this session):** stripped phantom Phase-56 plan checklists
that had been copy-pasted into the ROADMAP details of all 9 not-yet-planned phases
(57-65), each with a cascading-checkbox artifact; replaced with `**Plans**: TBD
(not yet planned)`. Phase 56's own plan list untouched.

## Phase 55B Update (2026-06-14, HISTORICAL) — HARD GATE GREEN; 2 FOLLOW-ONS OPEN

**Status:** Phase complete — ready for verification
(and we fixed + verified) three real bugs the auth wall had masked. The fidelity gate — the
phase's whole purpose — now holds POY-as-KOY live. 1397 alerter tests green, tree clean.
4 commits this session on `feat/phase-55-full-corpus` (see below). Phase NOT yet
verified/complete: 2 follow-ons + the formal verification/code-review gate remain.

Full detail: memory [[project_phase55b_hard_gate_green_2026_06_14]], `55B-A1-SMOKE.md`
(A1 PASS), `55B-RE-SMOKE.md` (runs 1-3). Superseded memories:
[[project_dev_farmos_18080_rejects_prod_bot_creds]] (RESOLVED), and the new
[[project_farmos_image_upload_needs_field_scoped_route]].

**Fixed + verified this session:**

- **Dev :18080 creds** — was a password mismatch (not a missing account). Reset dev
  `mushy-bot` via drush to match `secrets.env`; login now 200.

- **`bbd9212` image-attach** — the A1 `patchGroupAssetFiles` design was FALSIFIED live: this
  farmOS has no octet-stream route at `/api/file/file` (415, identical dev+prod; the upload
  path never worked) and the `file` field rejects jpg. Rewrote to the field-scoped route
  `POST /api/asset/group/{uuid}/image` (creates+links in one call; photos -> `image` field).
  `a1-probe.js` rewritten; A1 PASS. `patchGroupAssetFiles` removed.

- **`96d1cd0` fidelity-gate wiring** — main() called `processDraftsForCapture` WITHOUT
  `csvRowsForPage/csvBudget/pageDate`, so the gate guard was always false and EVERY draft
  auto-confirmed (re-smoke run 1 reproduced POY-committed-as-KOY). Wired the inputs at
  `backfill-notebook.js:1050`. Re-smoke run 2: IMG_3776 POY-misread-as-KOY HELD as
  `fidelity_cross_check_unverified`, not committed. 31 held / 33 committed.

- **`0526025` receipt dup false-positive** — session aggregation credited the whole
  session's asset_ids to every constituent draft -> false `duplicate_asset_count=22` +
  inflated totals. Now credits one representative; rest `session_member:true` empty. Re-smoke
  run 3: `duplicate_asset_count: 0 (PASS)`, totals sane, hard gate intact.

**OPEN follow-ons (none blocking the hard-gate PASS; do as separate scoped pieces):**

1. **Strain gate (Phase 54.1) is ALSO unwired** in this driver — `curatedStrains` not passed
   at `backfill-notebook.js:1050`; `require('../src/config').strains` is empty. Needs a
   curated-strain SOURCE decision first (live farmOS `fungi_type` terms vs the hardcoded
   14/24 set). Not the 55B hard gate, but the same call-site gap.

2. **D-03 page-image-on-session, live** — the A1 attach mechanism is proven standalone
   (55B-A1-SMOKE.md), but the re-smoke routes via the per-page seeding_session and the image
   landing on the session group asset is NOT yet confirmed (F2 reconcile, runbook STEP 7).

**RESUME STEPS (next session):**

1. Decide whether to do follow-on #1 (#strain-gate source) and/or #2 (#image-on-session F2).
2. Then close 55B-04 (write `55B-04-SUMMARY.md`), run phase verification + completion
   (code-review gate still pending). The parked 73-page full-corpus run stays Phase 55 /
   GA2-owned and gated on Cycle-2 farmer sign-off — NOT unblocked by this re-smoke alone.

**Re-smoke mechanics (for the next runner):** GA1 isolation = throwaway pg on :5433
(`docker run ... postgres:14`), DATABASE_URL points there; prod alerter stays UP (Option A;
prod watchdog polls :5432 only). Harness loads creds in-process (sandbox blocks bash from
reading secrets.env); `--farmer=santi` (NOT `--farmer santi`); runbook STEP 0 `/jsonapi`
check is wrong for this farmOS, use `/api`. `.planning/backfill/` is gitignored (run dirs are
throwaway). Re-smoke writes to dev farmOS :18080 (rebuild-acceptable; assets accumulate across
re-runs -> idempotent reuse, so a clean asset count needs a fresh farmOS).

### Original pause (2026-06-10) — superseded, kept only as the "what 55B-01..04 shipped" record

- **55B-01:** `patchGroupAssetFiles` helper (REMOVED 2026-06-14, falsified) + RED scaffolds.
- **55B-02:** Commit-time CSV fidelity hold gate (`fidelity_cross_check_no_csv`/`_unverified`/
  `_nonseeding`; `buildCsvBudget`/`consumeCsvBudget`). Now actually wired (`96d1cd0`).

- **55B-03:** `aggregateSeedingDraftsToSessionJson` + session dispatch + page-image attach
  (attach rewired to field-scoped route `bbd9212`; attribution fixed `0526025`).

- **55B-04:** `55B-RE-SMOKE-RUNBOOK.md` authored; live re-smoke now RUN (runs 1-3 above).

## Phase 54 Closeout (2026-05-24/25, plans 01-04)

**Shipped autonomously, in sequence:**

- **54-01 (`bfcde26`):** `scripts/backfill-notebook.js` — CLI surface, prod-guard (refuses ':8082'/'prod'), santi-only hard gate (exit 4), IMG_3775..IMG_3861 page-range filter, synthetic capture dispatcher. 29 hermetic tests.
- **54-02 (`99e3f98`):** Auto-confirm short-circuit. New `extraction-db.getDraftsForCapture(captureId)`. Per-draft flip to `'confirmed'` with `needs_review_reason='bulk_backfill_santi'` audit marker (T-54-06). commit-router dispatch + summaries.log (ASCII-only, em-dash-scrubbed). In-loop santi assertion (T-54-05 defense-in-depth). Pulled forward `.planning/backfill/` to .gitignore. +18 tests.
- **54-03 (`f4923e4`):** Extractor `onLlmCall` observer hook (opt-in; live capture paths unchanged). Fires for both initial + schema-retry calls with `{ts, captureId, model, in/out tokens, latency_ms, raw_response, request_hash, error}`. Observer throws caught + warn-logged. Backfill harness wires `makeResponsesObserver(fd)` writing append-only JSONL with 2026-05-24 cost rate table (Sonnet 3/15, Haiku 0.80/4.00 per MTok). `runIdExistsGuard` exits 6 on collision (T-54-10). +5 extractor tests + 8 backfill tests.
- **54-04 (`31b31bf`):** `scripts/build-backfill-receipt.js` — parseCsv (quoted notes), computeCsvDiff (case-insensitive strain match), renderPageSection, computeAggregate with **Phase 51 intra-cycle upsert-stability check** (substitutes for N/A May-22 stub-enrichment per BACK-08 resolution), buildReceipt called from main() finally{} (T-54-13 crash-resilient audit). Cycle 1/2 RUNBOOKs authored. 19 hermetic tests.

**Test baseline:** 1232 pass / 9 skipped / 0 fail (was 1151 pre-Phase-54). +81 net.

**No deviations beyond:**

- .gitignore .planning/backfill/ pulled forward to Plan 02 (Rule 2 — would have leaked per-run JSONLs into commits otherwise).
- 54-CYCLE-1/2 RUNBOOKs authored as part of 54-04 (orchestrator-directed; the runbook artifacts are operator-facing docs, building them is non-disruptive).
- DRAFT_STATUS_CONFIRMED literal is `'confirmed'` (matches Phase 39 / commit-db / confirm-state-machine canonical value), not `'confirmed_by_farmer'` (plan spec fall-back).
- Real-run bootstrap (`createBackfillContext` lifting from src/index.js) NOT YET WIRED — documented in 54-CYCLE-1-RUNBOOK step 7 as ~30 min follow-on. Hermetic seams prove every behavior; the missing piece is connecting the canonical alerter bootstrap.

**Operator next step:** before running Cycle 1, lift the canonical pool+pipeline bootstrap from `src/index.js` into a `createBackfillContext()` helper (or write a small `live-fire-54.js` driver that does the bootstrap inline), then follow `54-CYCLE-1-RUNBOOK.md` from step 1.

## Today's Closeout (2026-05-24)

**48-LIVE-FIRE on dev (DONE — commit `d3bb6a3`):**

- First attempt 422'd — real farmOS field config enforces `fungi_type NOT NULL`, falsifying Phase 48's Gray Area A LOCK ("anonymous fungi session asset"). The Plan 02 design didn't survive contact with real farmOS schema.
- User's framing: "session is to block like Playlist is to version on shotgrid" — different kinds, both first-class. Right shape is `asset--group` (stock `farm_group` module, not currently enabled on either dev or prod farmOS).
- Interim pivot: removed session-asset preflight entirely; children commit with `parent=[sourceBlock]` only. 13/13 hermetic tests green at new counts (16 assets / 11 logs; legacy 6/5; partial-fail 8 DELETEs).
- Re-run live-fire dev: PASS in 4.4s. 16 assets + 11 seeding logs. Lineage walks clean.
- Design note for farmos team dropped at `.planning/notes/2026-05-24-session-as-asset-group-design.md`; mirrored into farmos repo, committed there as `3049cb0`.

**49-SHIP-GATE A2 partial (DONE — commit `7ac92ea`):**

- Discard applied to `6edaaba` (May-22 seeding draft, was `expired`) via `discard-drafts.js`.
- Companion `e3a564` already discarded 2026-05-23 (Phase 45 ack-debt sweep), reason NULL; left as-is.
- Live-fire extraction (Step 6) NOT RUN — Plan 04's `EVAL_RUN_LIVE=1` branch in `sessions.test.js` is an explicit no-op (`return` early). The "live-fire" was documented but not implemented; building it would be scope expansion.

**May-22 inoc in PROD farmOS (DONE — commit `24b8fab`):**

- 4 ancestor parents stubbed via direct API POST with structured notes marker `STUB - awaits 2025-paper-scan backfill; ... upsert layer (Phase 51) will enrich in-place on backfill arrival.`
- `260304_SHI_5` = `5de992ca-...`, `260118_SHI_23` = `5d70eaec-...`, `260118_SHI_26` = `92f83fe6-...`, `260118_KOY_12` = `91459b30-...`. `260425_KOY_4` pre-existed.
- `scripts/live-fire-48.js` (corrected harness) against prod: 11 children + 11 seeding logs in 3.5s. Zero source-block duplicates (findAssetByName reused all 5).
- Sample lineage walks (verified): `260522_SHI_1 -> 260304_SHI_5`, `260522_KOY_7 -> 260118_KOY_12`, `260522_KOY_11 -> 260425_KOY_4` — matches fixture.
- Paper trail: `.planning/notes/2026-05-24-prod-write-receipt.md` + `2026-05-24-prod-write-receipt-uuids.json`.

**v1.10 milestone + Phase 51 filed (in `24b8fab`):**

- ROADMAP.md gains v1.10 "Order-Independent Writes (upsert-by-stable-identity)" milestone.
- Phase 51 specifies: `upsertFungiAsset` + `upsertLog` + set-union merge per array field + conflict-surfacing on scalars + etag-on-PATCH concurrency + property-test gates (order independence + stub enrichment + conflict surfacing).
- Driver: tonight's stub strategy works under current `findAssetByName` lookup, but the stubs only get enriched (rather than just reused) once Phase 51 lands the merge layer. Independently, this makes the 2025-paper-scan backfill safe in any order vs. live captures, and makes observation-of-unknown-asset (today's UAT principle) a real path.

**Phase 50 LIVE-FIRE Step 3 (BLOCKED on wire-level quote rendering — 4 findings filed):**

- Hermetic still green (1032 pass / 9 skipped / 0 fail). Schema columns all present. Alerter healthy.
- Triggered the runbook trigger ("harvest of nothing"); LLM extracted as observation (not commit_failed as runbook anticipated) — went through `extraction_preview` + later (via Santi-driven retry with "999999_FAKE_99") `commit_outcome_ack` after YES.
- **The `commit_outcome_ack` IS quote-wired and dispatched cleanly (no warn logs); but on Santi's phone it rendered as a plain bubble with NO QUOTE attachment.** Controlled curl probe (manual /v2/send with a valid quote payload) reproduced the same — REST 201 OK, capabilities advertise `quotes`, but client renders unquoted.
- Disposition: **DEFER to the alerter-Python port** (`.planning/todos/pending/2026-05-14-port-alerter-to-farm-agent-python.md`). Patching this in the current Node+REST+signal-cli stack means forking a Go wrapper that's being replaced anyway. Phase 50 stays HERMETIC-ATTESTED ONLY; live-fire QUOT-01..06 attestation moves to the Python port's wire-level smoke.

## Findings filed 2026-05-24 (Phase 50 LIVE-FIRE byproducts)

All in `.planning/todos/pending/`:

1. **`...phase50-quote-rendering-broken-end-to-end.md`** (CRITICAL, defer-to-python-port) — REST returns 201 on quote-bearing sends but no quote bubble renders on Signal clients. Affects every QUOT-* requirement.
2. **`...signal-capture-missing-followup-messages.md`** (HIGH) — Inbound farmer messages after the first one in a draft thread don't land in `signal_capture`. The bot processes them (draft gets edited, YES gets handled) but the rows are missing. Breaks Phase 50 quote routing AND Phase 51 stub-merge audit.
3. **`...phase50-quote-thread-missing-on-extraction-preview-and-ask-back.md`** (high) — Phase 50 wired only `commit_outcome_ack` + `confirm_ack`; the highest-traffic farmer-ack (`extraction_preview`) and the disambiguator (`ask_back`) are unwired.
4. **`...phase50-extraction-preview-related-draft-id-null.md`** (medium) — `extraction_preview` outbound rows land with `related_draft_id=NULL` despite the draft existing at dispatch time. Forensic blocker.

## Pending operator runbooks

- **Phase 50 LIVE-FIRE Steps 3-8** — DEFERRED end-of-2026-05-24 (wire-level bug; rolling into Python port).

## Previously: Phase 46 close-out (kept for context)

## Current Position

Phase: 63 (chamber-alerter) — EXECUTED 8/8 plans, NOT YET VERIFIED
Next: run verify-work + code-review on Phase 63, then decide the 6 open items above
Plans: 8 plans / 16 tasks / 4 waves, all executed 2026-07-25 (every task RED-first)
Status: Awaiting verification gate; branch left unmerged for review
Branch: `feat/phase-63-chamber-alerter` (tree clean)
Last activity: 2026-07-25 -- Phase 63 executed autonomously, 8/8 plans

Phases 56-62 are COMPLETE (summaries on disk: 6/4/4/4/4/3/12 plans respectively).
Phase 62 shipped 12 plans with no closeout section below and no code-review artifact —
see "Open before v1.12 closes".

**Phase 63 execution notes (as shipped):**
- Every task carried an explicit RED step, witnessed before implementation.
- Parity is the spec and `state.js` is internally inconsistent. Four asymmetries are
  reproduced-and-pinned by `*_parity_quirk_*` tests, NOT fixed: tick/pi does not fast-fire
  while pi_liveness/pi does; sensor fires on 1 error but recovers on 5; sht30/scd41
  watchdogs never see Tier B/C overrides; heartbeat `==` hour vs scheduler `>=` hour.
  All four are filed in 63-07-SUMMARY.md as Phase-64 intentional-delta CANDIDATES.
- The only sanctioned behavioural change is the CHM-02 TZ fix (Toronto/UTC → Montevideo).
- `63-RESEARCH.md` Pitfall 3 was found factually wrong about the tick/pi call site and
  corrected on-branch (`44cab25`) — do not re-derive Phase 64 plans from the old text.

## Open before v1.12 closes

- **Phase 62 has no REVIEW artifact** despite being the largest phase (12 plans) and
  carrying the origin-guard hard constraint. Its decision-coverage gate also reported 0/7
  and was overridden (see the note at the top of this file); no evidence verify-phase
  confirmed the decisions directly. Run the code-review gate before Phase 64.
- **Phase 57 has no REVIEW artifact** either.
- **Phase 55B never closed**: no `55B-04-SUMMARY.md`, verification `human_needed`, no
  SECURITY doc. The milestone moved past it.
- **Three manual/live-fire legs are open and unattested**: 55B F2 reconcile, Phase 56
  host boot on elder-plops, Phase 63 SC1 live send to f1. All feed Phase 64/65.
- **Branch sprawl**: `feat/phase-56-foundation` is ~285 commits ahead of `main` and spans
  phases 56-63. Resolve before the Phase 65 cutover, where rollback needs to be clean.

**v1.12 phase map:**

- Phase 56: Foundation (FND-01..05) — asyncio skeleton, tenancy, migrations, schema-parity gate, Foray CI seam
- Phase 57: Signal I/O (SIG-01..04) — signal-cli JSON-RPC, durable outbound, routing, Phase-50 quote fix
- Phase 58: Capture + Transcription (CAP-01..02) — envelope capture, off-loop Whisper
- Phase 59: Event Gate (GATE-01) — rule prefilter + Haiku classifier
- Phase 60: Extraction Pipeline (XTR-01..03) — multimodal tool-use, SeedingSession, B5 minting
- Phase 61: Confirm Loop (CNF-01..02) — YES/NO/EDIT FSM parity, race-safe watchdog
- Phase 62: farmOS Write Path (FWR-01..04) — httpx client, origin guard FIRST, stable-identity, fidelity gate
- Phase 63: Chamber Alerter (CHM-01..02) — ROS-bridge WS alerts, TZ Montevideo fix
- Phase 64: Parity Gate (PAR-01..03) — >=95% field match on isolated :5434, intentional-delta list
- Phase 65: Cutover (CUT-01..03) — stop-start runbook, <2min rollback drill, observation window

**Hard constraints (baked into phases):**

- Origin guard (FWR-04) commits FIRST in Phase 62, before any write path runs
- Parity gate (Phase 64) uses isolated :5434 DB only — never shared prod Timescale
- Big-bang cutover: no dual-stack on shared DB; rollback = stop-py/start-node
- v1.11 CSV fidelity hard gate and v1.10 upsert-by-stable-identity preserved byte-identical
- Intentional-delta list (TZ fix, quote-ts coercion, fmtNum) enumerated in Phase 64 and excluded from parity threshold

## Previous Milestones

**v1.6 — VPS Hub + Outage/Recovery Stack (Shipped 2026-05-10/11; scaffolding deferred)**

**v1.5 shipped 2026-05-09** (audit: `.planning/v1.5-MILESTONE-AUDIT.md`, status tech_debt — 16/17 reqs):
Phases 27 (PID), 28 (mode primitive), 29 (alerter modes), 30 (schedule), 31 (forcing modes).

**v1.6 progress (no REQUIREMENTS.md yet):**

- Phase 32 — VPS multi-purpose hub (WireGuard MVP): SHIPPED 2026-05-10. Hetzner CX22; wg-hub `10.66.0.0/24`; fc1 + elder-plops + farmer #1 (LIVE) + farmers #2/#3 configured.
- Phase 33 — VPS heartbeat receiver + Tier 1 Signal alert: SHIPPED 2026-05-11. Closes backlog 999.43 Tier 1.
- Phase 999.43.1 — ntfy.sh Tier 2 out-of-band push: SHIPPED 2026-05-11 (promoted from backlog). Closes the actual 11h-blind incident class.
- Phase 34 — VPS uptime-kuma outside-in monitoring: SHIPPED 2026-05-11. 4 monitors UP.
- Phase 35 — VPS Tier A backup (age-encrypted nightly tarball): SHIPPED 2026-05-11. ~20KB/day. ⚠ SPOF: `id_ed25519` decrypt key not yet offline (operator-acknowledged, deferred).

**2026-05-11 backlog sweep:** closed 10 items end-to-end (999.41/.22/.39/.40/.31/.32/.36/.24/.42/.49) + filed 999.50 + SEED-009. 5 prod changes deployed live to fc1.

**Carried from v1.3 (not blocking v1.4):**

- 19 FarmOS admin actions — deferred to v1.5; gated on Zoy/farm-team availability
- 20 Alert cooldown tuning — deferred to v1.5; calendar-gated (Phase 17 live ≥1 week)
- ALRT-07 snooze receive-side — tracked as backlog 999.15 (signal-cli-rest-api linked-device limitation)

**v1.4 pre-gates to check before Phase 24:**

- ComfyUI on elder-plops promoted from dev-use to prod (systemd unit, restart policy, health check)
- Retention policy for continuous raw snapshots agreed with operator
- Farmer expectations set: v1.4 delivers detection + visibility, not autonomous intervention

## Performance Metrics

**Velocity:**

- Total plans completed: 98 (v1.0 + v1.1 + v1.2 + v1.2.1 + v1.3 Phase 17)
- Average duration: ~25 min/plan (estimated)
- v1.2 plans completed: 0

**Recent Trend:**

- v1.1: 6 plans in 2 days
- v1.2.1: 11 plans autonomous same-session
- Trend: Stable

*Updated after each plan completion*

## Accumulated Context

### Roadmap Evolution

- Phase 26 added: Dual sensor publishing + offline alarms — SHT30/SCD41 slot topics (fc1/temperature + fc1/humidity as slot 1 SHT30 w/ SCD41 fallback; fc1/temperature_2 + fc1/humidity_2 as slot 2 SCD41 always) + Signal alerts on sensor offline. Motivation: SCD41 RH suspected ~4% high vs external meters; need a live second opinion once SHT30 is replugged.

### Decisions

- [v1.1] fc-system-sync ships /etc config via git — wifi/systemd changes need only `git push fc1/prod`
- [v1.2] Compose v2 first — independent, unblocks FarmOS work on a clean stack
- [v1.2] Camera phase before FarmOS — daily snapshot depends on fc_camera; idle-rate trickle provides scheduled capture
- [v1.2] FarmOS daily report runs on elder-plops (not Pi) — pulls from TimescaleDB + Flask on 8765
- [Phase 14]: SOAK_PASS: true — canonical stall recovery confirmed in 9s via 1Hz graph-poll fix
- [Phase 15-sensor-warmup-grace-period]: SENS-01 promoted from backlog/out-of-scope to active v1.2.1 requirement with Phase 15 traceability
- [Phase 15]: SOAK_PASS: true — WARN->OK transition at 25s post-node-init; no humidifier actuation in grace window; Phase 16 sensor_health topic confirmed live
- [Phase 16-system-health-panel]: Flatten DiagnosticStatus KeyValue[] into plain JS object before WebSocket broadcast for easy browser consumption
- [Phase 16-system-health-panel]: rosReady flips true immediately before node.spin() so it reflects full subscription readiness
- [Phase 16-system-health-panel]: Camera feed light duplicated in strip rather than relocated — preserves inline context in camera panel during soak
- [Phase 16-system-health-panel]: Dedicated WS opened in health view for sensor_health — avoids reworking shared telemetry WS
- [Phase 16]: SMOKE_PASS: true — all 6 lights have labels, live data, and computable states on live stack
- [v1.3 roadmap]: Alert engine lives in bridge (alerter.js) not on Pi — Pi-offline detection requires elder-plops vantage point
- [v1.3 roadmap]: Farmer dashboard is vanilla HTML/CSS/JS served from bridge /farmer — no framework, no build step
- [v1.3 roadmap]: FarmOS data proxied server-side via GET /farmos/summary — avoids CORS and cookie-collision issues
- [v1.3 roadmap]: Phase 17 and Phase 18 are parallel-safe — alerter.js and farmer/index.html share no code
- [v1.3 roadmap]: Phase 19 depends on Phase 18 (extends existing farmer page); Phase 20 depends on Phase 17 being live ≥1 week
- [v1.4 phase-25]: backlog 999.15 rescoped from "unblock snooze receive" into full capture channel (text + audio + images → local Whisper → Anthropic LLM reply); farmOS event writes deferred to follow-up phase (seed SEED-002)
- [v1.4 phase-25]: LLM = Anthropic API; transcription = local dedicated container on elder-plops (no audio leaves the box); single-farmer model preserved (no multi-recipient this phase)
- [v1.4 phase-25]: SPEC.md lives at `.planning/phases/25-bidirectional-signal-farmer-robot-capture-channel/25-SPEC.md` (renamed from `999.15-*` on 2026-04-20 so GSD tooling resolves `phase=25` correctly)
- Express 5 uses app.router (not app._router) for route stack inspection in tests
- ffmpeg requires -f mp4 explicit format when output path has non-.mp4 extension
- telemetry column is 'time' aliased as captured_at for db.js caller compatibility
- timelapse network_mode: host matches alerter pattern — TIMESCALE_HOST=localhost resolves via host namespace
- [Phase 25-03] Lazy faster-whisper import + dual-shape transcribe(string|object) bridges Wave 1 capture.js and Wave 0 RED test contracts
- [Phase 25-03] Smoke uses literal /data path (no .resolve()) — symlinked /data on elder-plops would defeat in-container V12 ALLOWED_ROOT
- [Phase 25-04] SYSTEM_PROMPT locked verbatim — changes require new plan; max_tokens=150 caps prompt-injection blast radius (D-12)
- [Phase 25-04] MAX_HISTORY_ROWS=20 cap on 24h history (D-10); slice(-20) keeps oldest-first
- [Phase 25-05] D-03 capture-error indicator narrowed at ship: row.degraded=true persists for transcribe failures (UAT-7) but NOT for LLM-compose failures (UAT-5) — fallback writes only the reply column. Operationally acceptable; gap tracked in deferred-items.md.
- [999.1-01] Extract migration helpers into schema_migration.js (vs guarding module.exports in index.js) — keeps test require pure since index.js calls rclnodejs.init() at top level
- Bridge buffer-replay poller live-path also uses ON CONFLICT DO NOTHING — backfill races with live inserts when reconnect happens mid-second.
- [Phase 28-02] Modes block landed under new fc_controller: scope (alongside /**:) — preserves D-04 back-compat for nodes that don't read modes; last-section-wins for any duplicates
- [Phase 28-02] active_mode: fruiting declared explicitly; D-04 fallback reserved only for stripped-modes-block forks
- [Phase 28-03] Mode-aware control hot path: ModeView + _resolve_active_mode (D-08) + band-aware error projection (D-09) + ramp-to-defended-edge (D-10) + nearest-defended-edge bypass (D-11). PID kernel math byte-identical to Phase 27.
- [Phase 28-03] D-04 back-compat triggered by NaN sentinel on band_low/band_high (math.isnan check); legacy target_humidity + humidity_tolerance synthesize fruiting-shape ModeView when YAML modes block absent.
- [Phase 28-04] current_mode topic + set_mode service + on_set_parameters_callback shipped — defense-in-depth PID range bounds at the rcl boundary mirror the bridge allowlist Phase 28-05 will enforce
- [Phase 28-04] Asymmetric republish: validator queues next-tick drain (rclpy applies param after callback returns); service handler publishes synchronously (param applied before set_parameters returns)
- [Phase 28-04] Rule 1 fix: get_parameters_by_prefix('modes.') returns empty in rclpy Jazzy with trailing dot; use 'modes' (no trailing dot)
- [Phase 28-05] Bridge POST /control/param mounted with lazy rosNode wrapper — pattern template for any future bridge ROS-client route; route registered statically, handler reads module-level rosNode at request time, 503 pre-init
- [Phase 28-05] Bridge allowlist range bounds duplicate Phase 28-04 controller validator (T-28-09 defense in depth) — pid_kp[0,5], pid_ki[0,1], pid_kd[0,20]
- [Phase 28-06] Layer 2 transport pivoted SSH→fc_buffer HTTP relay (D-B1) — bridge container has no ssh binary; fc_buffer owns atomic /var/lib/fc-core/runtime_overrides.yaml write with .bak retention; path allowlist via realpath() defeats traversal+symlink+prefix-lookalike (T-28-20)
- [Phase 28-07] Overlay scope = fc_controller only (D-17); other 5 nodes keep parameters=[LaunchConfiguration('config_file')] verbatim
- [Phase 28-07] PI_HOST default 172.16.10.5 (wg0); fc1-ts removed as stale post-v1.5.0.1 (memory feedback_ssh_tailscale)
- [Phase 28-07] colcon build order in deploy.sh = fc_msgs first, then fc_core (Pitfall 5 explicit)
- [37-02] signal.js uses isStringTarget/isGroupTarget boolean discriminators (functional equivalent of PATTERNS.md typeof inline check; required for invalid-target validation gate)
- [37-03] @-prefix-aware command regex + status keyword dropped (no handler exists in snooze.js)
- [37-04] SIGNAL_GROUP_ID is the bare internal_id form, NOT the prefixed group.<...> id form — alerter signal.js wraps internally. 37-SMOKE Probe A documented the 400 failure when passing the prefixed form; 37-RUNBOOK §2 calls this out explicitly.
- [37-04] Boot-log lines `[boot] signal defaultTarget = …` + `[boot] farmer-map entries = N` are operator-visible mitigation for T-37-04-01 (wrong-group leak) and T-37-04-03 (slug-typo mis-attribution); 37-RUNBOOK §5 makes both lines a hard pre-attestation gate.
- [37-04] Tasks 1+2 executed sequentially on main; Task 3 (live attestations) deferred to operator — requires three live farmers + operator-authored .env, none automatable from executor seat.
- [38-01] ObservationLogBase exported (no .refine) alongside ObservationLog (with .refine) — Zod discriminatedUnion requires pure z.object inputs; downstream validator must re-apply state-or-notes check when type==='observation'.
- [38-01] DRAFT_JSON_SCHEMA shape is `{$ref: '#/definitions/Draft', definitions: {Draft: {anyOf: [...]}}}` -- draft-7, Anthropic-compatible as a single JSON object; Plan 03 passes verbatim as tools[0].input_schema.
- [38-01] Activity name enum hardcoded to 7 values (sterilize, sterilize_failed, water, relocate, cold_shock, archive_spent, contam) per CONTEXT D-04.
- [Phase ?]: [38-04] 3-turn cap semantics: currentTurns+1 >= maxAskbackTurns triggers needs_review (off-by-one fix vs plan text)
- [Phase ?]: [38-04] fmtNum exported from message.js (was internal); preview-builder requires it per plan key_links
- [38-07] Plan 03 shipped two API-shape bugs that mocked-client unit tests didn't catch: (a) zod-to-json-schema named output is {$ref, definitions} but Anthropic input_schema requires top-level type=object (fix: inlineTopLevelRef in extractor.buildToolSpec); (b) few-shot tool_use blocks had no matching tool_result in following user turns (fix: tool_result blocks closing tu_fewshot_1/2 in system.js + tu_fewshot_3 prepended in extractor.buildInitialUserContent). Backlog candidate: live-API smoke test in CI/pre-deploy.
- [38-07] Ground-truth adaptation: mushdatadump v1.6 CSVs are page-grain (829 entries across 73 JPEGs), NOT per-image. Aligning rows to JPEG regions requires OCR (out of scope). Eval reduced to per-image schema-validity + B5 regex-validity + confidence calibration; richer per-event ground truth deferred to Plan 08.
- [38-07] Eval verdict: PASS (100% schema conformance, 100% combined field-or-ask-back across 73 fixtures; 48/73 produced regex-valid B5 block_names; wall time 742s; cost ~$1-3 with prompt caching).
- [Phase ?]: 44-05: D-17 supersession — fmtHistory stops reading signal_capture.llm_reply (column kept for audit)
- [Phase ?]: 44-05: D-18 truncation — inbound 200ch / outbound 400ch per-stream caps in merged fmtHistory
- [Phase ?]: 44-05: D-19 prompt field — lastBotOutbound rendered as distinct '## Last thing you said to the farmer' block
- [Phase ?]: Phase 44-06 path B: alerter secrets via env_file — tenants/mossrock/secrets.env (required:false); root .env retains shared secrets until v1.9
- [v1.8 lesson, 44-04]: Anthropic SDK contract surprise — `signal` belongs in the request-options second arg of `client.messages.create(body, opts)`, NOT inside `body`. The SDK strict-validates the body schema and rejects unknown keys with 400 `invalid_request_error`. jest.fn() unit mocks accept any param shape, so this is invisible until a real SDK touches a real API. Caught by EVAL_RUN_LIVE=1 live-fire on round 1; fixed in `1429684` (test flipped from codifying-the-bug to asserting-SDK-correct-shape). Reinforces [[feedback_unit_tests_dont_catch_wiring]] — live-fire is the real ship-gate.
- [Phase ?]: FND-05 gate: grep-in-pytest primary (Phase 56); import-linter .lint-imports secondary committed but inert until Phase 63 chamber/ lands
- [Phase ?]: [57-01] signal_api_url uses _pick Tier-D default, not _must_env (URL not a secret)
- [Phase ?]: [57-01] outbound_repo.insert_outbound: fail-open try/except, returns {ok:false,reason} never raises (T-57-01-01/D-02)
- [Phase ?]: [57-01] FakeOutboundRepo + signal_http fixture in conftest.py for Wave 2 plan re-use
- [Phase ?]: merge.py: copy.deepcopy for deepClone; golden fixture from Node merge.js; 8 cross-language parity cases

### Pending Todos

- **Phase 25 pre-gate (NEXT SESSION):** spike `signal-cli` receive-unblock — recommended path is re-register `+59891840205` as primary using 4G router SIM SMS verification (NOT link mode). Receive 400 + identity-trust loss on alerter rebuild discovered live 2026-04-25 during Phase 26 deploy. R1 is load-bearing for the entire bidirectional capture channel; do NOT plan R2-R7 until the spike proves at least one path works. See `.planning/phases/25-bidirectional-signal-farmer-robot-capture-channel/25-SPEC.md` § Pre-Gate.
- Phase 17 pre-gate: verify 4G router SMS exposure and complete Signal registration before writing alerter.js
- Phase 18 pre-gate: verify CORS from farmer phone Tailscale IP; audit bridge replay coverage for humidifier initial state
- Phase 19 pre-gate: confirm farm team readiness for FarmOS admin actions or document proxy-around path

### Blockers/Concerns

- **Phase 46 D-09 (HUMAN DECISION):** runtime globals `pi_offline_min=15` from
  `src/chambers/fc-core/config/fc_config.yaml:137` (TRANSIENT_LOCAL replayed
  by bridge to alerter) makes chamber-dark TTF ~23min minimum, structurally
  too slow for the deterministic data-flow trigger. Need either: (a) hard-code
  <3min in `rules.js:isPiOffline` fc1LastMsgTs branch independent of
  `piOfflineMin`, (b) introduce a separate `fc1_dark_min` global, or
  (c) treat env-var as a hard floor that globals cannot exceed. Decision
  required before CD-02/CD-03 fully close. See 46-03-SMOKE.md "D-09 finding".

- **Phase 25 R1 unproven:** signal-cli receive returns HTTP 400 today (linked-secondary device limitation); without R1, of the capture channel's downstream value is reachable. Requires SIM-bearing 4G router for primary re-registration spike.
- Phase 17: Signal primary-account registration on 4G router SIM is a manual pre-phase step (~1-2h); cannot begin coding until complete
- Phase 19: FarmOS admin actions (FC-1 asset, farmos_agent permissions) depend on farm team availability — document proxy-around path at phase start if admin access is delayed
- Phase 20: Cannot begin cooldown tuning until Phase 17 has been live for ≥1 week
- Phase 52 live-fire-52.js awaits operator run on dev farmOS :18080; see .planning/phases/52-.../52-LIVE-FIRE.md

### Quick Tasks Completed

| # | Description | Date | Commit | Directory |
|---|-------------|------|--------|-----------|
| 260518-tbi | 999.53: persist Anthropic token usage in signal_capture for cost visibility | 2026-05-19 | a3ec164 | [260518-tbi-999-53-persist-anthropic-token-usage-in-](./quick/260518-tbi-999-53-persist-anthropic-token-usage-in-/) |
| 260518-tcj | 999.51 (partial): align bridge control_experiment test srvName with live un-namespaced paths | 2026-05-19 | f1a4331 | [260518-tcj-999-51-mechanical-bridge-srvname-fix](./quick/260518-tcj-999-51-mechanical-bridge-srvname-fix/) |
| 260529-ean | Periodic sensor_health heartbeat republish in fc_controller to stop alerter freshness-watchdog false alarms (NOT yet deployed to fc1) | 2026-05-29 | 403caaa | [260529-ean-add-periodic-sensor-health-heartbeat-rep](./quick/260529-ean-add-periodic-sensor-health-heartbeat-rep/) |
| Phase 44 P00 | 5min | 4 tasks | 11 files |
| Phase 44 P05 | 12min | 2 tasks | 5 files |
| Phase 44 P06 | 25 | 3 tasks | 7 files |
| Phase 44 P03 | 5m44s | 2 tasks | 9 files |
| Phase 55B-fidelity-corpus-unblock P03 | 12min | 2 tasks | 2 files |
| Phase 56-foundation P03 | 5min | 1 tasks | 2 files |
| Phase 62-farmos-write-path P03 | 10m | 3 tasks | 3 files |
| Phase 62-farmos-write-path P06 | 214 | 2 tasks | 2 files |
| Phase 62-farmos-write-path P07 | 423 | 2 tasks | 2 files |
| Phase 62-farmos-write-path P11 | 1200 | 2 tasks | 5 files |

## Deferred Items

Items acknowledged and deferred at **v1.11 milestone close on 2026-06-14** (22 open artifacts; all known, none gating the ship):

| Category | Item | Status |
|----------|------|--------|
| debug | alerter-co2-only-not-pi | root-cause-found |
| quick_task | 260518-tbi-999-53-persist-anthropic-token-usage | shipped (`a3ec164`); stale index entry |
| quick_task | 260518-tcj-999-51-mechanical-bridge-srvname-fix | shipped (`f1a4331`); stale index entry |
| quick_task | 260529-ean-periodic-sensor-health-heartbeat | shipped (`403caaa`, not yet deployed to fc1); stale index entry |
| todo | 2026-05-14-port-alerter-to-farm-agent-python | open (drives v1.12) |
| todo | 2026-05-21-alerter-tz-montevideo-local-time-rendering | open |
| todo | 2026-05-24-eval-strain-regex-rejects-ca3-wedge | open |
| todo | 2026-05-24-mc-vpd-display-and-control-buttons | open |
| todo | 2026-05-24-observation-of-unknown-asset-should-backfill-not-fail | open |
| todo | (1 more pending todo) | open |
| seeds | SEED-001..010 | dormant (future-scoped) |
| uat | 55B-HUMAN-UAT.md (live F2 reconcile, D-03) | partial — 1 pending |
| verification | 55B-VERIFICATION.md | human_needed (live F2 reconcile) |
| verification | (1 prior-phase carry) | as previously noted |

v1.11-specific carry-forward (owned by the parked full-corpus run / v1.13):

- Full 73-page corpus run parked (Phase-55/GA2, Cycle-2 farmer sign-off).
- Strain gate unwired in the backfill driver (code review CR-02/WR-06) — needs a curated-strain source decision.
- Session `qty>1` whole-page rollback (code review CR-01) — fix before full run.
- No `55B-SECURITY.md` (security_enforcement on); secure-phase not run.
- **Planning hygiene:** live `REQUIREMENTS.md` is stale v1.7/v1.9 content; `MILESTONES.md` missing v1.6–v1.9 entries — reconcile in a dedicated cleanup.

Items acknowledged and deferred at v1.4 milestone close on 2026-05-01:

| Category | Item | Status | Note |
|----------|------|--------|------|
| verification | 11-VERIFICATION.md | human_needed | pre-v1.4 carry-forward |
| verification | 12-VERIFICATION.md | human_needed | pre-v1.4 carry-forward |
| verification | 13-VERIFICATION.md | gaps_found | pre-v1.4 carry-forward |
| verification | 16-VERIFICATION.md | human_needed | pre-v1.4 carry-forward |
| verification | 17-VERIFICATION.md | human_needed | pre-v1.4 carry-forward |
| verification | 23-VERIFICATION.md | human_needed | farmer-attested live; doc artifact pending cron + visual confirmation |
| uat | 12-HUMAN-UAT.md | partial — 5 pending | pre-v1.4 carry-forward |
| uat | 16-HUMAN-UAT.md | partial — 0 pending | doc-artifact stale |
| uat | 23-HUMAN-UAT.md | partial — 0 pending | farmer-attested; doc-artifact stale |
| uat | 23-UAT.md | partial — 0 pending | doc-artifact stale |
| uat | 26-HUMAN-UAT.md | partial — 2 pending | both pending items signal-cli-trust blocked, not Phase 26 substance (memory: project_signal_cli_link_gotchas) |
| seed | SEED-001 runtime config delivery | dormant | future-scoped |
| seed | SEED-002 farmOS event writer | dormant | Phase 25 follow-up |
| seed | SEED-003 farmer app MC section | dormant | future-scoped |

**Decision rationale:** all v1.2-era verification/UAT gaps were never material to v1.4 work. v1.4 ships with full farmer attestation on Phases 21-26. Documentation artifacts will be retroactively cleaned up alongside future related work, not as standalone backlog entries.
| Phase 999.1 P01 | 6 | 2 tasks | 4 files |
| Phase 999.1 P03 | 5m25s | 2 tasks | 4 files |
| Phase 28 P01 | 25min | 4 tasks | 8 files |
| Phase 28 P02 | 2m31s | 2 tasks | 2 files |
| Phase 28 P03 | 17min | 2 tasks | 3 files |
| Phase 28 P04 | 12min | 3 tasks | 2 files |
| Phase 28 P05 | 3min | 2 tasks | 3 files |
| Phase Phase 28 PP06 | 10min | 2 tasks tasks | 5 files files |
| Phase 28 P07 | 752s | 3 tasks | 2 files |
| Phase Phase 37 P02 P37-02 | 12min | 3 tasks | 6 files |
| Phase 37 P03 | 25min | 3 tasks | 4 files |
| Phase 38 P01 | 12min | 3 tasks | 8 files |
| Phase 38 P04 | 25min | 3 tasks | 7 files |
| Phase 38 P06 | 8min | 2 tasks | 3 files |
| Phase 38 P07 | 70min | 2 of 3 tasks | 9 files (incl. 2 Plan 03 Rule 1 fixes) |

## Session Continuity

Last session: 2026-07-25 — Phase 63 executed autonomously, 8/8 plans shipped.
Next up: **verify + code-review Phase 63**, then work the remaining open items in the
Phase 63 section at the top of this file. Item 1 (Plan 02 package-legitimacy gate) was
signed off by the operator 2026-07-26; 5 items remain.

(Superseded: the pre-execution wave plan was 1 → {01, 02, 03} · 2 → {04, 05, 06} ·
3 → {07} · 4 → {08}. All four waves are done.)

(Superseded 2026-07-13 pointer: "Next up: Phase 57 (Signal I/O)" — Phases 57-62 have all
since shipped. Phase 56 complete + verified + code-reviewed 2026-06-15; the elder-plops
alerter-py host-boot check remains an open manual leg.)

(Historical, pre-v1.12) Next up: Phase 45 (NORTH-STAR commit_failed ack + replay outstanding silent-failure drafts `b8a1e586` Vikki Rambo + `1fb28e70` Santi LIMA). Optional: 24-h v1.8 soak observation before starting Phase 45 scope work. v1.8 cutover already complete (alerter recreated 01:41:58 ART; bridge already on Phase 46 code).

Previously: kick off v1.8 Phase 1 (event-gate + signal_outbound). Plan-01 = 100-capture hand-classification smoke from mushdatadump-prod, BEFORE spec-locking the gate. Reference notes:

  - .planning/notes/2026-05-17-is-this-an-event-gate.md (event-gate design)
  - .planning/notes/2026-05-17-llm-outbound-amnesia.md (signal_outbound table shape)
  - [[project_2026_05_17_findings_discussion_decisions]] (scope lock)

v1.7 phase order (hard sequencing):
  Phase 36: Signal Pre-gate — MUST ship before anything else (PRE-01/02)
  Phase 37: Multi-farmer Routing — MUST ship before extraction (ROUTE-01..03)
  Phase 38: Extraction Pipeline — can start after 37 (EXT-01..05)
  Phase 39: Farmer Confirmation Loop — after 38 (CONF-01..05)
  Phase 40: FarmOS Write Path — after 39; parallel-safe with 38/39 against fixtures (FOS-01..06)
  Phase 41: Ingestion Harness — after 38; parallel-safe with 40 (INGEST-01..04)
  Phase 42: SHI-on-Sawdust Pilot — last; requires 40+41+39 (PILOT-01..06)

---
*Roadmap phases: v1.0 (1–8), v1.1 (9–10), v1.2 (11–13), v1.2.1 (14–16), v1.3 (17–20), v1.4 (21–26), v1.5 (27–31), v1.5.0.1 (27.1, 27.2), v1.6 (32–35 + 999.43.1), v1.12 (56–65)*
*Last updated: 2026-07-25 — Phase 63 executed, 8/8 plans*

**Last completed:** Phase 62 (farmos-write-path) — 12 plans, 2026-07-13

**Current Phase:** 63 (chamber-alerter) — 8/8 plans executed; verification gate pending

## Operator Next Steps

Every open item below is now tracked in Plane (MUSHY). Ticket is the source of truth;
this list is the index.

- **MUSHY-49** — run verify-work + code-review on Phase 63, and retro-close the same
  gate on Phases 57 and 62 (neither has a REVIEW artifact).
- **MUSHY-44** — decide keep-or-fix on the 4 Node parity quirks. Blocks Phase 64
  (MUSHY-4): the parity gate scores them as matches while prod keeps the defect.
- **MUSHY-46** — land the v1.12 branch stack on main. Blocks Phase 65 (MUSHY-5):
  rollback is only clean if main represents what is deployed. Main has none of 56-63.
- **MUSHY-47** — the 3 pre-existing DB-test failures (`test_confirm_repo` ×2,
  `test_persistence` ×1). Invisible in CI because they skip without a DB.
- **MUSHY-48** — tenant config `FARMOS_USERNAME: farmos_agent` never matched the real
  `mushy-bot` account; silent 400 on every commit if alerter-py boots off the config.
- **MUSHY-45** — deployed Tier-A backup script is missing the signal-cli staging block,
  so the Signal identity is not in the nightly backup. Was audit #4, previously unticketed.
- **MUSHY-50** — formally close Phase 55B (no 04-SUMMARY, verification `human_needed`).
- Manual leg still open, no ticket of its own (it is Phase 63's stated Done condition,
  tracked on **MUSHY-3**): live pi-offline Signal alert to f1 on fc-core stop.
- ~~Plan 02 package-legitimacy gate~~ — DONE, operator-approved 2026-07-26.

## Triage sweep 2026-07-26

Suite re-run independently and confirmed: **842 passed / 36 skipped / 0 failed**.

- Phase 63 moved to **In Progress** in Plane (was Todo) — executed, not verified.
- 7 tickets filed for previously untracked work (MUSHY-44..50).
- Audit `docs/AUDIT-2026-07-02.md` top-10 is now fully ticketed; item 4 (Tier-A backup)
  was the only gap and is MUSHY-45.
- The 3 live-fire deferral todos for Phases 58/59/60 sat in `.planning/todos/` root where
  triage never looked (audit item 10); moved into `todos/pending/`. They already carry
  tickets MUSHY-21/22/23.
- `milestone/fc1-humidity-mvp` deleted — fully merged into main, 0 ahead.
- Branch survey posted to MUSHY-32. Still stranded and unticketed:
  `fix/mute-signal-convo-spam` (26 ahead) and `hotfix/pwm-cap-0.9` (6 ahead / 741 behind).
- Tooling note: the `plane-mossrock` MCP server (plane-mcp-server 0.2.10) 404s against
  this Plane build — it does not use the `/api/v1/` path the instance serves. Plane work
  this session went through the REST API directly.

*(The three lines above previously read "Last updated: 2026-05-11", "Last completed: Phase 35",
"Planned Phase: 37" — stale since v1.6. Corrected 2026-07-25.)*
