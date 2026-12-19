"""
tests/chamber/test_state.py -- the alert FSM (port of state.js).

state.js is the highest-risk file in the port and it is internally inconsistent
(see the call-site matrix in 63-07-PLAN.md). Tests named *_parity_quirk_* pin
behaviour that looks wrong and is reproduced deliberately.
"""

import pytest

from farm_agent.chamber import rules, state

MIN = 60_000
BOOT = 1_700_000_000_000


def _mode(name="fruiting", target=0.90, low=0.88, high=0.92, defend="low"):
    return {"name": name, "target_humidity": target,
            "band_low": low, "band_high": high, "defend_side": defend}


# ---------------------------------------------------------------------------
# initial_state
# ---------------------------------------------------------------------------


def test_initial_state_has_all_six_types_ok():
    st = state.initial_state(BOOT)
    assert set(st.per_type) == {"rh", "sensor", "pi", "humidifier", "sht30", "scd41"}
    assert all(e.state == "OK" for e in st.per_type.values())


def test_initial_state_seeds_sensor_last_seen_to_boot_not_none():
    """Phase 26 Plan 03: a never-seen sensor must not fire before the grace window.

    None would make (now - last_seen) meaningless; seeding to boot means the
    watchdog starts counting from startup.
    """
    st = state.initial_state(BOOT)
    assert st.sht30_last_seen_ms == BOOT
    assert st.scd41_last_seen_ms == BOOT
    assert st.booted_at_ms == BOOT


def test_alert_types_and_severity_are_exact():
    assert state.ALERT_TYPES == ["rh", "sensor", "pi", "humidifier", "sht30", "scd41"]
    assert state.SEVERITY == {
        "rh": "WARN", "sensor": "CRITICAL", "pi": "CRITICAL",
        "humidifier": "WARN", "sht30": "CRITICAL", "scd41": "CRITICAL",
    }


def test_cooldown_is_severity_conditional(chamber_config):
    cfg = chamber_config(ALERT_COOLDOWN_MIN="30", ALERT_CRITICAL_COOLDOWN_MIN="60")
    assert state.cooldown_ms("rh", cfg) == 30 * MIN          # WARN
    assert state.cooldown_ms("pi", cfg) == 60 * MIN          # CRITICAL


def test_is_snoozed_boundary():
    e = state.AlertEntry(snoozed_until=1_000)
    assert state.is_snoozed(e, 999) is True
    assert state.is_snoozed(e, 1_000) is False      # js:84 uses `now < snoozedUntil`
    assert state.is_snoozed(state.AlertEntry(), 999) is False


# ---------------------------------------------------------------------------
# has_mode_context -- the cold-boot gate (js:244)
# ---------------------------------------------------------------------------


def test_has_mode_context_false_before_any_mode_event():
    assert state.has_mode_context(state.initial_state(BOOT)) is False


@pytest.mark.parametrize(
    "field", ["mode_received_at_ms", "overrides_received_at_ms", "globals_received_at_ms"]
)
def test_has_mode_context_true_after_any_of_the_three(field):
    st = state.initial_state(BOOT)
    setattr(st, field, BOOT + 1_000)
    assert state.has_mode_context(st) is True


# ---------------------------------------------------------------------------
# resolve_effective_config -- Tier A/B/C matrix (js:192-237)
# ---------------------------------------------------------------------------


def _st_with_mode(cfg_now, **over):
    st = state.initial_state(BOOT)
    st.current_mode = _mode()
    st.mode_received_at_ms = cfg_now
    st.ws_connected = True
    for k, v in over.items():
        setattr(st, k, v)
    return st


def test_tier_a_applies_when_mode_is_fresh(chamber_config):
    """rh_target/rh_band come from the live ROS mode, not env (js:216-217)."""
    cfg = chamber_config(ALERT_RH_TARGET="90", ALERT_RH_BAND="3", ALERT_MODE_STALE_MIN="5")
    now = BOOT + 10 * MIN
    st = _st_with_mode(now - 1 * MIN)
    eff = state.resolve_effective_config(st, cfg, now)

    assert eff.freshness.state == "fresh"
    assert eff.freshness.source == "mode"
    assert eff.rh_target == 90.0                 # 0.90 * 100
    assert eff.rh_band == pytest.approx(2.0)     # ((0.92-0.88)/2)*100
    assert eff.band_low == pytest.approx(88.0)
    assert eff.band_high == pytest.approx(92.0)
    assert eff.mode_name == "fruiting"


def test_tier_a_drops_out_when_mode_is_stale(chamber_config):
    cfg = chamber_config(ALERT_RH_TARGET="90", ALERT_RH_BAND="3", ALERT_MODE_STALE_MIN="5")
    now = BOOT + 60 * MIN
    st = _st_with_mode(now - 6 * MIN)            # older than mode_stale_min
    eff = state.resolve_effective_config(st, cfg, now)

    assert eff.freshness.state == "stale"
    assert eff.freshness.source == "env"
    assert eff.rh_band == 3.0                    # env fallback, not the mode's 2.0


def test_tier_a_drops_out_when_ws_disconnected(chamber_config):
    cfg = chamber_config(ALERT_MODE_STALE_MIN="5")
    now = BOOT + 10 * MIN
    st = _st_with_mode(now - 1 * MIN, ws_connected=False)
    eff = state.resolve_effective_config(st, cfg, now)
    assert eff.freshness.state == "stale"


def test_ws_connected_none_counts_as_connected(chamber_config):
    """js:195 -- `state.wsConnected !== false`. None is tolerated as connected."""
    cfg = chamber_config(ALERT_MODE_STALE_MIN="5")
    now = BOOT + 10 * MIN
    st = _st_with_mode(now - 1 * MIN, ws_connected=None)
    assert state.resolve_effective_config(st, cfg, now).freshness.state == "fresh"


def test_cold_start_grace_when_mode_never_arrived(chamber_config):
    """js:232 -- within the boot grace, absence of a mode is 'cold', not 'stale'."""
    cfg = chamber_config(ALERT_MODE_BOOT_GRACE_SEC="60")
    st = state.initial_state(BOOT)
    eff = state.resolve_effective_config(st, cfg, BOOT + 30_000)
    assert eff.freshness.state == "cold"
    assert eff.freshness.source == "env"


def test_cold_becomes_stale_past_the_grace(chamber_config):
    cfg = chamber_config(ALERT_MODE_BOOT_GRACE_SEC="60")
    st = state.initial_state(BOOT)
    eff = state.resolve_effective_config(st, cfg, BOOT + 90_000)
    assert eff.freshness.state == "stale"


def test_tier_b_per_mode_overrides_apply_when_fresh(chamber_config):
    cfg = chamber_config(ALERT_OOB_N="5", ALERT_COOLDOWN_MIN="30")
    now = BOOT + 10 * MIN
    st = _st_with_mode(now - 1 * MIN)
    st.alerter_overrides = {"fruiting": {"oob_n": 2, "cooldown_min": 7}}
    eff = state.resolve_effective_config(st, cfg, now)
    assert eff.oob_n == 2
    assert eff.cooldown_min == 7


def test_tier_b_ignored_for_a_different_mode_name(chamber_config):
    cfg = chamber_config(ALERT_OOB_N="5")
    now = BOOT + 10 * MIN
    st = _st_with_mode(now - 1 * MIN)
    st.alerter_overrides = {"pinning": {"oob_n": 2}}      # not the active mode
    assert state.resolve_effective_config(st, cfg, now).oob_n == 5


def test_tier_c_applies_even_when_mode_is_stale(chamber_config):
    """THE point of Tier C (js:199-207): pi_offline_min must hold precisely when
    fc1 is offline -- which is exactly when the mode has gone stale."""
    cfg = chamber_config(ALERT_PI_OFFLINE_MIN="5", ALERT_SENSOR_OFFLINE_MIN="5")
    st = state.initial_state(BOOT)
    st.alerter_globals = {"pi_offline_min": 12, "sensor_offline_min": 9}
    eff = state.resolve_effective_config(st, cfg, BOOT + 90 * MIN)   # stale

    assert eff.freshness.state == "stale"
    assert eff.pi_offline_min == 12        # global override survived
    assert eff.sensor_offline_min == 9


def test_tier_c_applies_in_all_three_freshness_branches(chamber_config):
    cfg = chamber_config(ALERT_HEARTBEAT_HOUR="8")
    globals_ = {"heartbeat_hour": 21}
    now = BOOT + 10 * MIN

    fresh = _st_with_mode(now - 1 * MIN); fresh.alerter_globals = globals_
    cold = state.initial_state(BOOT); cold.alerter_globals = globals_
    stale = state.initial_state(BOOT); stale.alerter_globals = globals_

    assert state.resolve_effective_config(fresh, cfg, now).heartbeat_hour == 21
    assert state.resolve_effective_config(cold, cfg, BOOT + 10_000).heartbeat_hour == 21
    assert state.resolve_effective_config(stale, cfg, BOOT + 90 * MIN).heartbeat_hour == 21


def test_stale_effective_config_suspends_the_rh_rule(chamber_config):
    """The 2026-05-07 guard, end to end: resolver -> rules.is_rh_oob.

    A frozen cached RH of 10% during an outage must NOT page the farmer.
    """
    cfg = chamber_config()
    st = state.initial_state(BOOT)
    eff = state.resolve_effective_config(st, cfg, BOOT + 90 * MIN)
    assert eff.freshness.state == "stale"
    assert rules.is_rh_oob(10.0, eff) is False


def test_cold_effective_config_does_not_suspend_rh(chamber_config):
    """Only 'stale' suspends -- 'cold' still evaluates (Pitfall 1)."""
    cfg = chamber_config(ALERT_MODE_BOOT_GRACE_SEC="60")
    st = state.initial_state(BOOT)
    eff = state.resolve_effective_config(st, cfg, BOOT + 10_000)
    assert eff.freshness.state == "cold"
    assert rules.is_rh_oob(10.0, eff) is True


# ---------------------------------------------------------------------------
# drive_alert_type -- the generic FSM (js:94-178)
# ---------------------------------------------------------------------------


def _cfg(chamber_config, **over):
    return chamber_config(**over)


def test_ok_to_pending_on_first_oob(chamber_config):
    cfg = _cfg(chamber_config, ALERT_OOB_N="5", ALERT_OOB_WINDOW_MIN="3")
    e, actions = state.drive_alert_type(state.AlertEntry(), "rh", True, {}, BOOT, cfg)
    assert e.state == "PENDING"
    assert e.oob_count == 1
    assert e.first_oob_at == BOOT
    assert actions == []


def test_pending_to_firing_needs_both_count_and_window(chamber_config):
    """js:106-107 -- oob_count >= oob_n AND the window has elapsed. Both."""
    cfg = _cfg(chamber_config, ALERT_OOB_N="3", ALERT_OOB_WINDOW_MIN="3")
    e = state.AlertEntry()
    now = BOOT
    for i in range(3):
        e, actions = state.drive_alert_type(e, "rh", True, {}, now + i * 1_000, cfg)
    assert e.state == "PENDING"          # count reached, window has NOT
    assert actions == []

    e, actions = state.drive_alert_type(e, "rh", True, {}, now + 4 * MIN, cfg)
    assert e.state == "FIRING"
    assert len(actions) == 1
    assert actions[0]["kind"] == "send"


def test_firing_repeats_only_after_cooldown(chamber_config):
    cfg = _cfg(chamber_config, ALERT_OOB_N="1", ALERT_OOB_WINDOW_MIN="0",
               ALERT_COOLDOWN_MIN="30")
    e, actions = state.drive_alert_type(state.AlertEntry(), "rh", True, {}, BOOT, cfg)
    assert e.state == "FIRING" and len(actions) == 1

    e, actions = state.drive_alert_type(e, "rh", True, {}, BOOT + 10 * MIN, cfg)
    assert actions == []                                   # inside cooldown

    e, actions = state.drive_alert_type(e, "rh", True, {}, BOOT + 31 * MIN, cfg)
    assert len(actions) == 1                               # cooldown elapsed


def test_snoozed_entry_transitions_but_does_not_send(chamber_config):
    """js:110 -- the FSM still advances; only the send is suppressed."""
    cfg = _cfg(chamber_config, ALERT_OOB_N="1", ALERT_OOB_WINDOW_MIN="0")
    e = state.AlertEntry(snoozed_until=BOOT + MIN)
    e, actions = state.drive_alert_type(e, "rh", True, {}, BOOT, cfg)
    assert e.state == "FIRING"
    assert actions == []


def test_pending_resets_to_ok_when_back_in_band(chamber_config):
    cfg = _cfg(chamber_config, ALERT_OOB_N="5", ALERT_OOB_WINDOW_MIN="3")
    e, _ = state.drive_alert_type(state.AlertEntry(), "rh", True, {}, BOOT, cfg)
    e, actions = state.drive_alert_type(e, "rh", False, {}, BOOT + 1_000, cfg)
    assert e.state == "OK"
    assert e.oob_count == 0 and e.first_oob_at is None
    assert actions == []                     # no recovery message from PENDING


def test_firing_recovers_after_oob_n_in_band_samples(chamber_config):
    """js:159-160 -- recovery counts in-band samples against config.oob_n."""
    cfg = _cfg(chamber_config, ALERT_OOB_N="3", ALERT_OOB_WINDOW_MIN="0")
    e = state.AlertEntry(state="FIRING", first_oob_at=BOOT, last_fired_at=BOOT)
    for i in range(2):
        e, actions = state.drive_alert_type(e, "rh", False, {}, BOOT + i * 1_000, cfg)
        assert actions == []
    e, actions = state.drive_alert_type(e, "rh", False, {}, BOOT + 5 * MIN, cfg)
    assert e.state == "OK"
    assert actions[0]["kind"] == "recovery"
    assert actions[0]["duration_ms"] == 5 * MIN


def test_drive_alert_type_does_not_mutate_the_input_entry(chamber_config):
    """Node cloned before mutating (js:96). Callers rely on the old entry surviving."""
    cfg = _cfg(chamber_config, ALERT_OOB_N="1", ALERT_OOB_WINDOW_MIN="0")
    original = state.AlertEntry()
    returned, _ = state.drive_alert_type(original, "rh", True, {}, BOOT, cfg)
    assert original.state == "OK"
    assert returned is not original


# ---------------------------------------------------------------------------
# Fast-fire -- Pitfall 3, per CALL SITE (see the plan's matrix)
# ---------------------------------------------------------------------------


def test_fast_fire_config_zeroes_the_debounce(chamber_config):
    cfg = _cfg(chamber_config, ALERT_OOB_N="5", ALERT_OOB_WINDOW_MIN="3")
    ff = state._fast_fire(cfg)
    assert ff.oob_n == 1
    assert ff.oob_window_min == 0
    assert ff.cooldown_min == cfg.cooldown_min        # everything else preserved


def test_pi_liveness_fires_on_first_detection(chamber_config):
    """js:546-547 -- pi bypasses the debounce on the pi_liveness path.

    The 3-minute threshold inside is_pi_offline IS the flap protection; layering
    oob_n=5 / oob_window_min=3 on top would push FIRING out to ~11 minutes and
    defeat Phase 46's whole design intent.
    """
    cfg = _cfg(chamber_config, ALERT_OOB_N="5", ALERT_OOB_WINDOW_MIN="3",
               ALERT_PI_OFFLINE_MIN="5")
    st = state.initial_state(BOOT)
    st.ws_connected = False
    st.ws_last_connected_ms = BOOT
    now = BOOT + 90 * MIN     # past the startup grace, ws down well past threshold

    st, actions = state.transition(
        st, {"type": "pi_liveness", "ws_connected": False, "ros_connected": True}, now, cfg
    )
    assert st.per_type["pi"].state == "FIRING"
    assert any(a["kind"] == "send" and a["alert_type"] == "pi" for a in actions)


def test_tick_fires_pi_as_fast_as_the_health_poll(chamber_config):
    """MUSHY-44 quirk 1 -- FIXED 2026-08-19. Replaces
    test_parity_quirk_tick_pi_does_not_fast_fire.

    Node fast-fired pi only from the pi_liveness path (js:547); the periodic
    tick (js:580) debounced the same outage through oob_n / oob_window_min. The
    alert was therefore SLOWEST exactly when the fast path was broken, and
    MUSHY-96 showed the fast path does break -- the 10s health poll failed for
    hours while the tick kept running. A dark chamber controller must not wait
    for a debounce.
    """
    cfg = _cfg(chamber_config, ALERT_OOB_N="5", ALERT_OOB_WINDOW_MIN="3",
               ALERT_PI_OFFLINE_MIN="5")
    st = state.initial_state(BOOT)
    st.ws_connected = False
    st.ws_last_connected_ms = BOOT
    now = BOOT + 90 * MIN

    st, actions = state.transition(st, {"type": "tick"}, now, cfg)
    assert st.per_type["pi"].state == "FIRING"
    assert [a for a in actions if a.get("alert_type") == "pi"], (
        "the tick path must fire pi immediately, like the health-poll path"
    )


def test_both_pi_paths_now_agree(chamber_config):
    """The asymmetry itself is gone: same outage, same verdict, either route."""
    cfg = _cfg(chamber_config, ALERT_OOB_N="5", ALERT_OOB_WINDOW_MIN="3",
               ALERT_PI_OFFLINE_MIN="5")
    now = BOOT + 90 * MIN

    via_tick = state.initial_state(BOOT)
    via_tick.ws_connected = False
    via_tick.ws_last_connected_ms = BOOT
    via_tick, _ = state.transition(via_tick, {"type": "tick"}, now, cfg)

    via_poll = state.initial_state(BOOT)
    via_poll.ws_connected = False
    via_poll.ws_last_connected_ms = BOOT
    via_poll, _ = state.transition(
        via_poll, {"type": "pi_liveness", "ws_connected": False, "ros_connected": False},
        now, cfg,
    )
    assert via_tick.per_type["pi"].state == via_poll.per_type["pi"].state


def test_parity_quirk_sensor_fires_on_one_error_recovers_on_five(chamber_config):
    """PINNED QUIRK -- js:354 vs js:359.

    The error branch passes a fast-fire config (oob_n=1); the in-band branch passes
    raw config (oob_n=5). drive_alert_type counts recovery against config.oob_n, so
    a sensor alert fires on ONE error event but needs FIVE clean ones to clear.
    """
    cfg = _cfg(chamber_config, ALERT_OOB_N="5")
    st = state.initial_state(BOOT)

    st, actions = state.transition(
        st, {"type": "sensor_health", "level": 2, "message": "I2C read failed"},
        BOOT + 2 * MIN, cfg,
    )
    assert st.per_type["sensor"].state == "FIRING"
    assert len([a for a in actions if a.get("alert_type") == "sensor"]) == 1

    for i in range(4):
        st, actions = state.transition(
            st, {"type": "sensor_health", "level": 0, "message": "ok"},
            BOOT + (3 + i) * MIN, cfg,
        )
        assert st.per_type["sensor"].state == "FIRING", "recovered too early"

    st, actions = state.transition(
        st, {"type": "sensor_health", "level": 0, "message": "ok"}, BOOT + 8 * MIN, cfg
    )
    assert st.per_type["sensor"].state == "OK"
    assert actions[0]["kind"] == "recovery"


def _healthy_pi(st, now):
    """Keep the pi detector quiet.

    D-07 suppresses per-sensor alerts while pi is FIRING, so a sensor test with
    a dark Pi proves nothing about the sensor path. This matters more since
    quirk 1 was fixed: the tick now fast-fires pi, so a stale-Pi fixture reaches
    FIRING far sooner than it used to and silently masks the sensor.
    """
    st.ws_connected = True
    st.ros_connected = True
    st.ws_last_connected_ms = now
    st.fc1_last_msg_ts = now
    return st


def test_sensor_watchdogs_honour_a_tier_c_override(chamber_config):
    """MUSHY-44 quirk 3 -- FIXED 2026-08-19. Replaces
    test_parity_quirk_sensor_watchdogs_ignore_tier_c_overrides.

    js:610/621 built sensorCfg from RAW config, so a global sensor_offline_min
    override never reached the sht30/scd41 watchdogs despite D-01 saying
    detectors consume the effective config. It failed SILENTLY -- an operator
    widening the threshold got no effect and no error, the same trap as
    MUSHY-48's dead tenant config and MUSHY-90's unwired hook.
    """
    cfg = _cfg(chamber_config, ALERT_SENSOR_OFFLINE_MIN="5")
    now = BOOT + 30 * MIN                                # > env 5min, < global 600min
    st = _healthy_pi(state.initial_state(BOOT), now)
    st.alerter_globals = {"sensor_offline_min": 600}     # 10h -- must suppress
    st.globals_received_at_ms = BOOT
    st.sht30_last_seen_ms = BOOT

    st, _ = state.transition(st, {"type": "tick"}, now, cfg)
    assert st.per_type["sht30"].state != "FIRING", (
        "a Tier C override must reach the sensor watchdogs (was FIRING on the "
        "5min env value before the fix)"
    )


def test_sensor_watchdog_still_fires_past_the_overridden_threshold(chamber_config):
    """Honouring the override must not disable the watchdog."""
    cfg = _cfg(chamber_config, ALERT_SENSOR_OFFLINE_MIN="5")
    now = BOOT + 30 * MIN
    st = _healthy_pi(state.initial_state(BOOT), now)
    st.alerter_globals = {"sensor_offline_min": 20}      # 30min elapsed > 20min
    st.globals_received_at_ms = BOOT
    st.sht30_last_seen_ms = BOOT

    st, _ = state.transition(st, {"type": "tick"}, now, cfg)
    assert st.per_type["sht30"].state == "FIRING"


# ---------------------------------------------------------------------------
# mode_update -- Pitfall 6
# ---------------------------------------------------------------------------


def test_mode_update_resets_dedup_for_rh_and_humidifier(chamber_config):
    cfg = _cfg(chamber_config, ALERT_OOB_N="5", ALERT_OOB_WINDOW_MIN="3")
    st = state.initial_state(BOOT)
    st.per_type["rh"] = state.AlertEntry(
        state="PENDING", oob_count=4, first_oob_at=BOOT, ctx={"in_band_count": 2}
    )

    st, _ = state.transition(
        st, {"type": "mode_update", "mode": _mode()}, BOOT + MIN, cfg
    )
    assert st.per_type["rh"].oob_count == 0
    assert st.per_type["rh"].first_oob_at is None
    assert st.per_type["rh"].ctx.get("in_band_count") == 0


def test_mode_update_preserves_cooldown(chamber_config):
    """Pitfall 6 (js:309) -- last_fired_at is deliberately NOT reset.

    Otherwise a mode swap would re-page the farmer about an alert they were just
    told about.
    """
    cfg = _cfg(chamber_config, ALERT_OOB_N="1", ALERT_OOB_WINDOW_MIN="0",
               ALERT_COOLDOWN_MIN="30")
    st = state.initial_state(BOOT)
    # ws must be UP or resolve_effective_config returns stale freshness, which
    # suspends the RH rule entirely (js:195 + rules.js:17) -- the humidity sample
    # below would then read as in-band and emit a RECOVERY instead of exercising
    # the cooldown. initial_state seeds ws_connected=False, matching js:46.
    st.ws_connected = True
    st.per_type["rh"] = state.AlertEntry(state="FIRING", first_oob_at=BOOT,
                                         last_fired_at=BOOT)

    st, _ = state.transition(st, {"type": "mode_update", "mode": _mode()}, BOOT + MIN, cfg)
    assert st.per_type["rh"].last_fired_at == BOOT       # survived

    st, actions = state.transition(
        st, {"type": "humidity", "value": 10.0}, BOOT + 5 * MIN, cfg
    )
    assert actions == []                                  # still inside cooldown


def test_mode_update_leaves_other_types_untouched(chamber_config):
    cfg = _cfg(chamber_config)
    st = state.initial_state(BOOT)
    st.per_type["pi"] = state.AlertEntry(state="PENDING", oob_count=3, first_oob_at=BOOT)

    st, _ = state.transition(st, {"type": "mode_update", "mode": _mode()}, BOOT + MIN, cfg)
    assert st.per_type["pi"].oob_count == 3               # js:302 loops rh+humidifier only


# ---------------------------------------------------------------------------
# Suppression + grace windows
# ---------------------------------------------------------------------------


def test_pi_firing_suppresses_rh_evaluation(chamber_config):
    """Phase 46 D-07 (js:270) -- chamber-dark subsumes per-sensor noise."""
    cfg = _cfg(chamber_config, ALERT_OOB_N="1", ALERT_OOB_WINDOW_MIN="0")
    st = state.initial_state(BOOT)
    st.per_type["pi"] = state.AlertEntry(state="FIRING", first_oob_at=BOOT, last_fired_at=BOOT)

    st, actions = state.transition(
        st, {"type": "humidity", "value": 10.0}, BOOT + 90 * MIN, cfg
    )
    assert st.per_type["rh"].state == "OK"
    assert actions == []


def test_brief_ws_reconnect_does_not_fire_pi(chamber_config):
    """MUSHY-123 -- a 7-second bridge restart must not say the chamber went dark.

    Trigger 1 used to measure now - ws_last_connected_ms, i.e. how long the
    socket had been UP, so any drop after a long healthy run fired instantly.
    """
    cfg = _cfg(chamber_config, ALERT_PI_OFFLINE_MIN="5")
    st = state.initial_state(BOOT)
    up = BOOT + 90 * MIN
    st, _ = state.transition(
        st, {"type": "pi_liveness", "ws_connected": True, "ros_connected": True}, up, cfg
    )
    st, actions = state.transition(
        st, {"type": "pi_liveness", "ws_connected": False, "ros_connected": True},
        up + 7_000, cfg,
    )
    assert st.per_type["pi"].state == "OK"
    assert actions == []

    # ...but a real outage still fires once it outlasts the threshold.
    st, actions = state.transition(st, {"type": "tick"}, up + 6 * MIN, cfg)
    assert st.per_type["pi"].state == "FIRING"


def test_startup_grace_suppresses_pi_for_60s(chamber_config):
    """js:514 -- a literal 60s, not mode_boot_grace_ms."""
    cfg = _cfg(chamber_config, ALERT_PI_OFFLINE_MIN="5")
    st = state.initial_state(BOOT)
    st.ws_connected = False
    st.ws_last_connected_ms = BOOT - 90 * MIN

    st, actions = state.transition(
        st, {"type": "pi_liveness", "ws_connected": False, "ros_connected": False},
        BOOT + 30_000, cfg,
    )
    assert actions == []
    assert st.per_type["pi"].state == "OK"


def test_warming_up_suppresses_rh(chamber_config):
    """js:270 -- sensor_health level 1 sets warming_up, which gates the RH rule."""
    cfg = _cfg(chamber_config, ALERT_OOB_N="1", ALERT_OOB_WINDOW_MIN="0")
    st = state.initial_state(BOOT)
    st, _ = state.transition(
        st, {"type": "sensor_health", "level": 1, "message": "warming"}, BOOT + 2 * MIN, cfg
    )
    assert st.warming_up is True

    st, actions = state.transition(st, {"type": "humidity", "value": 10.0}, BOOT + 3 * MIN, cfg)
    assert actions == []


# ---------------------------------------------------------------------------
# snooze + heartbeat
# ---------------------------------------------------------------------------


def test_snooze_all_sets_every_type(chamber_config):
    cfg = _cfg(chamber_config)
    st = state.initial_state(BOOT)
    until = BOOT + 24 * 60 * MIN
    st, _ = state.transition(
        st, {"type": "snooze", "alert_type": "all", "until_ms": until}, BOOT, cfg
    )
    assert all(st.per_type[t].snoozed_until == until for t in state.ALERT_TYPES)


def test_snooze_single_type(chamber_config):
    cfg = _cfg(chamber_config)
    st = state.initial_state(BOOT)
    st, _ = state.transition(
        st, {"type": "snooze", "alert_type": "rh", "until_ms": BOOT + MIN}, BOOT, cfg
    )
    assert st.per_type["rh"].snoozed_until == BOOT + MIN
    assert st.per_type["pi"].snoozed_until is None


def test_heartbeat_fires_after_the_hour_not_only_on_it(chamber_config):
    """SANCTIONED DELTA (MUSHY-44 item 4) -- js:662 gates on `hour ===
    heartbeat_hour`, but Plan 05's scheduler dispatches at `hour >=` and marks
    the day consumed, so an alerter restarted at 10:00 with heartbeat_hour=8
    burned the day silently. The reducer now uses `>=` too.

    Still at most one heartbeat per local day: the second tick is a no-op.
    """
    import datetime
    from zoneinfo import ZoneInfo

    cfg = _cfg(chamber_config, ALERT_HEARTBEAT_HOUR="8")
    tz = ZoneInfo(cfg.timezone)
    at_10 = int(datetime.datetime(2026, 7, 13, 10, 0, tzinfo=tz).timestamp() * 1000)
    at_08 = int(datetime.datetime(2026, 7, 13, 8, 30, tzinfo=tz).timestamp() * 1000)
    summary = {"rh": 91.0, "temp": 21.0, "co2": 800,
               "humidifier": "OFF", "humidifier_cycles": 2, "pi_last_seen_sec": 3}

    st = state.initial_state(BOOT)
    st, actions = state.transition(
        st, {"type": "heartbeat_tick", "summary": summary}, at_10, cfg
    )
    assert actions[0]["kind"] == "heartbeat"   # restarted at 10:00, day not burned
    assert st.last_heartbeat_day == "2026-07-13"

    # Same local day, on the hour: already consumed, so no second heartbeat.
    st, actions = state.transition(
        st, {"type": "heartbeat_tick", "summary": summary}, at_08, cfg
    )
    assert actions == []

    # A tick before the hour on a fresh day stays silent.
    at_07_next = int(datetime.datetime(2026, 7, 14, 7, 0, tzinfo=tz).timestamp() * 1000)
    st, actions = state.transition(
        st, {"type": "heartbeat_tick", "summary": summary}, at_07_next, cfg
    )
    assert actions == []


def test_heartbeat_bypasses_snooze(chamber_config):
    """js:664 -- the heartbeat is the farmer's proof the watchdog is alive."""
    import datetime
    from zoneinfo import ZoneInfo

    cfg = _cfg(chamber_config, ALERT_HEARTBEAT_HOUR="8")
    tz = ZoneInfo(cfg.timezone)
    at_08 = int(datetime.datetime(2026, 7, 13, 8, 0, tzinfo=tz).timestamp() * 1000)

    st = state.initial_state(BOOT)
    for t in state.ALERT_TYPES:
        st.per_type[t].snoozed_until = at_08 + 24 * 60 * MIN

    st, actions = state.transition(
        st, {"type": "heartbeat_tick",
             "summary": {"rh": 91.0, "temp": 21.0, "co2": 800,
                         "humidifier": "OFF", "humidifier_cycles": 0,
                         "pi_last_seen_sec": 1}},
        at_08, cfg,
    )
    assert actions[0]["kind"] == "heartbeat"


# ---------------------------------------------------------------------------
# Flap floor -- 2026-09-06 regression (farmer paged for a 6-second blip)
# ---------------------------------------------------------------------------


def _health(**values):
    return {"type": "sensor_health", "level": 0, "message": "ok", "values": values}


def _sensor_acts(actions):
    """Only the sht30/scd41 traffic -- the pi watchdog is a separate concern."""
    return [a for a in actions if a.get("alert_type") in ("sht30", "scd41")]


def _link_up(st):
    """A live link, so the pi watchdog neither fires nor subsumes the sensors."""
    st.ws_connected = True
    st.ws_disconnected_since_ms = None
    st.ros_connected = True
    st.ros_disconnected_since_ms = None
    st.fc1_last_msg_ts = None
    return st


def test_one_frame_of_sht30_fresh_false_does_not_page(chamber_config):
    """The 60s flap floor used to measure `now - last_seen_ms`.

    fc_controller publishes sensor_health once a minute, so that clock was
    already >= 60s on arrival and the floor gated nothing: a single frame with
    sht30_fresh='false' fired CRITICAL, and the next tick 30s later sent the
    RECOVERY. That pair is what reached the farmer at 17:11 on 2026-09-06.
    """
    cfg = _cfg(chamber_config, ALERT_SENSOR_FLAP_MIN_SEC="60")
    st = _link_up(state.initial_state(BOOT))
    now = BOOT + 90 * MIN                     # past the startup grace

    # a healthy frame, then a single unhappy one
    st, _ = state.transition(st, _health(sht30_fresh="true", scd41_fresh="true"), now, cfg)
    st, actions = state.transition(
        st, _health(sht30_fresh="false", scd41_fresh="true"), now + MIN, cfg
    )
    assert st.per_type["sht30"].state == "OK"
    assert _sensor_acts(actions) == []

    # and the tick must not invent a RECOVERY for an alert that never fired
    st, actions = state.transition(st, {"type": "tick"}, now + MIN + 30_000, cfg)
    assert _sensor_acts(actions) == []


def test_sht30_fresh_false_sustained_past_the_floor_pages(chamber_config):
    """The floor delays the page, it does not remove it. A real failure still fires."""
    cfg = _cfg(chamber_config, ALERT_SENSOR_FLAP_MIN_SEC="60")
    st = _link_up(state.initial_state(BOOT))
    now = BOOT + 90 * MIN

    st, _ = state.transition(st, _health(sht30_fresh="true", scd41_fresh="true"), now, cfg)
    st, _ = state.transition(
        st, _health(sht30_fresh="false", scd41_fresh="true"), now + MIN, cfg
    )
    st, actions = state.transition(
        st, _health(sht30_fresh="false", scd41_fresh="true"), now + 2 * MIN, cfg
    )
    assert st.per_type["sht30"].state == "FIRING"
    assert [a["kind"] for a in _sensor_acts(actions)] == ["send"]

    # the tick evaluates the same marker, so it cannot auto-recover a live failure
    st, actions = state.transition(st, {"type": "tick"}, now + 2 * MIN + 30_000, cfg)
    assert st.per_type["sht30"].state == "FIRING"
    assert _sensor_acts(actions) == []

    # recovery arrives only when the Pi says the sensor is fresh again
    st, actions = state.transition(
        st, _health(sht30_fresh="true", scd41_fresh="true"), now + 3 * MIN, cfg
    )
    assert st.per_type["sht30"].state == "OK"
    assert [a["kind"] for a in _sensor_acts(actions)] == ["recovery"]


# ---------------------------------------------------------------------------
# Controller restart -- MUSHY-159 (fc1 power-cycled 5x on 2026-09-06, silently)
# ---------------------------------------------------------------------------


def _uptime(sec):
    return _health(sht30_fresh="true", scd41_fresh="true", grace_elapsed_sec=str(sec))


def test_first_health_frame_only_records_a_baseline(chamber_config):
    """The ALERTER restarting must not read as the CONTROLLER restarting."""
    cfg = _cfg(chamber_config)
    st = _link_up(state.initial_state(BOOT))
    st, actions = state.transition(st, _uptime(9000.0), BOOT + 90 * MIN, cfg)
    assert actions == []
    assert st.controller_uptime_sec == 9000.0


def test_uptime_going_backwards_reports_a_restart(chamber_config):
    cfg = _cfg(chamber_config)
    st = _link_up(state.initial_state(BOOT))
    now = BOOT + 90 * MIN
    st, _ = state.transition(st, _uptime(9000.0), now, cfg)
    st, actions = state.transition(st, _uptime(12.0), now + MIN, cfg)

    sends = [a for a in actions if a["alert_type"] == "controller_restart"]
    assert len(sends) == 1
    assert sends[0]["severity"] == "WARN"
    assert "Controller restarted" in sends[0]["body"]


def test_a_settling_clock_is_not_a_restart(chamber_config):
    """fc1 has no RTC. timesyncd landing after boot moved grace_elapsed_sec 39s
    against wall time on 2026-09-06; that must not page anyone."""
    cfg = _cfg(chamber_config)
    st = _link_up(state.initial_state(BOOT))
    now = BOOT + 90 * MIN
    st, _ = state.transition(st, _uptime(700.0), now, cfg)
    st, actions = state.transition(st, _uptime(661.0), now + MIN, cfg)
    assert actions == []


def test_a_power_storm_escalates_once_then_holds(chamber_config):
    """The farmer asked to be told, not to be told once per flap."""
    cfg = _cfg(chamber_config)
    st = _link_up(state.initial_state(BOOT))
    now = BOOT + 90 * MIN
    st, _ = state.transition(st, _uptime(9000.0), now, cfg)

    bodies = []
    for i in range(1, 6):                     # five restarts, as fc1 actually did
        st, actions = state.transition(st, _uptime(10.0), now + i * MIN, cfg)
        st, _ = state.transition(st, _uptime(600.0), now + i * MIN + 1000, cfg)
        bodies += [a["body"] for a in actions if a["alert_type"] == "controller_restart"]

    assert len(bodies) == 2                   # first, then the escalation, then quiet
    assert "PROBLEM · WARN" in bodies[0]
    assert "PROBLEM · CRITICAL" in bodies[1]
    assert "2 restarts in the last hour" in bodies[1]
    assert len(st.controller_restarts) == 5   # all five still counted


def test_restarts_outside_the_window_do_not_escalate(chamber_config):
    cfg = _cfg(chamber_config)
    st = _link_up(state.initial_state(BOOT))
    now = BOOT + 90 * MIN
    st, _ = state.transition(st, _uptime(9000.0), now, cfg)
    st, first = state.transition(st, _uptime(10.0), now + MIN, cfg)

    later = now + MIN + 2 * 60 * MIN          # two hours on, a fresh situation
    st, _ = state.transition(st, _uptime(9000.0), later, cfg)
    st, second = state.transition(st, _uptime(10.0), later + MIN, cfg)

    assert [a["severity"] for a in first if a["alert_type"] == "controller_restart"] == ["WARN"]
    assert [a["severity"] for a in second if a["alert_type"] == "controller_restart"] == ["WARN"]


def test_a_missing_or_junk_uptime_field_is_ignored(chamber_config):
    cfg = _cfg(chamber_config)
    st = _link_up(state.initial_state(BOOT))
    now = BOOT + 90 * MIN
    st, a1 = state.transition(st, _health(sht30_fresh="true", scd41_fresh="true"), now, cfg)
    st, a2 = state.transition(
        st, _health(sht30_fresh="true", grace_elapsed_sec="n/a"), now + MIN, cfg
    )
    assert a1 == [] and a2 == []
    assert st.controller_uptime_sec is None


def test_pi_disabled_is_silent_but_still_holds_back_sensor_alerts(chamber_config):
    """ALERT_PI_ENABLED=false: no offline page, no recovery, and the dark chamber
    must not start paging about its sensors instead."""
    cfg = _cfg(chamber_config, ALERT_PI_ENABLED="false")
    st = _healthy_pi(state.initial_state(0), 0)
    two_days = 2 * 86_400_000
    sent = []
    for now in (3_600_000, two_days, two_days + 7_200_000):
        st, acts = state.transition(st, {"type": "tick"}, now, cfg)
        sent += acts
        assert st.per_type["pi"].state == "FIRING"
    back = two_days + 7_230_000
    for i in range(6):
        st, acts = state.transition(
            st,
            {"type": "pi_liveness", "ws_connected": True, "ros_connected": True,
             "fc1_last_msg_ts": back + i * 1000},
            back + i * 1000, cfg,
        )
        sent += acts
    assert st.per_type["pi"].state == "OK"
    assert sent == []
