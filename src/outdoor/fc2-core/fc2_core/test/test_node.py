"""ROS tests for fc2_controller. Run only in docker with --network none."""
import math
import time

import pytest

rclpy = pytest.importorskip('rclpy')
yaml = pytest.importorskip('yaml')

from fc2_core.fc2_node import Fc2Controller  # noqa: E402
from fc2_core.rule import WeatherReading  # noqa: E402
from fc2_core.valve import GuardedValve, SimValve  # noqa: E402
from rclpy.parameter import Parameter  # noqa: E402


def fresh_reading(*a, **k):
    return WeatherReading(20.0, 70.0, 5.0, 0.0, 0.1, '2026-10-30T12:00',
                          time.monotonic())


@pytest.fixture(scope='module')
def ros():
    rclpy.init()
    yield
    rclpy.shutdown()


@pytest.fixture
def node_factory(ros):
    made = []

    def make(overlay, fetch_fn=None, valve='guarded', **kw):
        if valve == 'guarded':
            valve = GuardedValve(SimValve(), 120.0)
        n = Fc2Controller(valve=valve, overlay_path=str(overlay),
                          fetch_fn=fetch_fn or fresh_reading,
                          clock_synced_fn=lambda: False, **kw)
        made.append(n)
        return n
    yield make
    for n in made:
        n.destroy_node()


def test_rejects_bad_param_and_leaves_overlay(node_factory, tmp_path):
    n = node_factory(overlay=tmp_path / 'o.yaml')
    r = n.set_parameters([Parameter('pulse_sec', value=500.0)])[0]
    assert not r.successful and not (tmp_path / 'o.yaml').exists()


def test_rejects_pin_change(node_factory, tmp_path):
    n = node_factory(overlay=tmp_path / 'o.yaml')
    assert not n.set_parameters([Parameter('valve_gpio_pin', value=5)])[0].successful


def test_good_param_persists(node_factory, tmp_path):
    n = node_factory(overlay=tmp_path / 'o.yaml')
    assert n.set_parameters([Parameter('pulse_sec', value=45.0)])[0].successful
    assert yaml.safe_load((tmp_path / 'o.yaml').read_text())['/**']['ros__parameters']['pulse_sec'] == 45.0


def test_fetch_failure_goes_fallback_valve_closed_at_destroy(node_factory, tmp_path):
    def fail(*a, **k): raise OSError('wifi down')
    n = node_factory(overlay=tmp_path / 'o.yaml', fetch_fn=fail)
    n.control_tick()
    assert n.last_decision.mode == 'fallback'
    n.valve.set_open(True); n.destroy_node()
    assert not n.valve.inner.is_open


def test_persists_node_params_but_not_startup_only(node_factory, tmp_path):
    n = node_factory(overlay=tmp_path / 'o.yaml')
    assert n.set_parameters([Parameter('weather_poll_sec', value=600.0)])[0].successful
    saved = yaml.safe_load((tmp_path / 'o.yaml').read_text())['/**']['ros__parameters']
    assert saved['weather_poll_sec'] == 600.0
    assert saved['timezone'] == 'America/Montevideo'
    assert 'cool_temp_c' in saved
    for name in ('valve_gpio_pin', 'valve_active_low', 'actuator_simulation_mode'):
        assert name not in saved


@pytest.mark.parametrize('value', [math.nan, math.inf])
def test_rejects_non_finite(node_factory, tmp_path, value):
    n = node_factory(overlay=tmp_path / 'o.yaml')
    assert not n.set_parameters([Parameter('hot_temp_c', value=value)])[0].successful
    assert not (tmp_path / 'o.yaml').exists()


def test_rejects_wrong_type(node_factory, tmp_path):
    n = node_factory(overlay=tmp_path / 'o.yaml')
    assert not n.set_parameters([Parameter('pulse_sec', value='60')])[0].successful


def test_rejects_unknown_timezone(node_factory, tmp_path):
    n = node_factory(overlay=tmp_path / 'o.yaml')
    assert not n.set_parameters([Parameter('timezone', value='Mars/Olympus')])[0].successful


def test_rejects_when_overlay_write_fails(node_factory, tmp_path):
    blocker = tmp_path / 'file'
    blocker.write_text('')
    n = node_factory(overlay=blocker / 'o.yaml')  # parent is a file
    assert not n.set_parameters([Parameter('pulse_sec', value=45.0)])[0].successful
    assert n.get_parameter('pulse_sec').value == 60.0


def test_weather_mode_with_fresh_reading(node_factory, tmp_path):
    n = node_factory(overlay=tmp_path / 'o.yaml')
    deadline = time.monotonic() + 5.0
    while time.monotonic() < deadline:
        n.control_tick()
        if n.last_decision.mode == 'weather':
            break
        time.sleep(0.05)
    assert n.last_decision.mode == 'weather'


def test_pin_unset_with_simulation_off_refuses_to_start(ros, tmp_path):
    with pytest.raises(ValueError, match='valve_gpio_pin'):
        Fc2Controller(
            overlay_path=str(tmp_path / 'o.yaml'), fetch_fn=fresh_reading,
            clock_synced_fn=lambda: False,
            parameter_overrides=[Parameter('actuator_simulation_mode', value=False)])


def test_builds_sim_valve_by_default(node_factory, tmp_path):
    n = node_factory(overlay=tmp_path / 'o.yaml', valve=None)
    assert isinstance(n.valve, GuardedValve) and isinstance(n.valve.inner, SimValve)
    assert n.valve.max_open_sec == 120.0
    assert n.set_parameters([Parameter('max_open_sec', value=90.0)])[0].successful
    assert n.valve.max_open_sec == 90.0


def test_base_config_declares_every_param_with_its_type():
    import os
    from fc2_core.fc2_node import DEFAULTS
    path = os.path.join(os.path.dirname(__file__), '..', '..', 'config', 'fc2_config.yaml')
    with open(path) as f:
        cfg = yaml.safe_load(f)['/**']['ros__parameters']
    assert set(cfg) == set(DEFAULTS)
    for k, v in cfg.items():
        assert type(v) is type(DEFAULTS[k]), k


class ManualTimer:
    """threading.Timer stand-in: fire() runs the guard's trip by hand."""

    def __init__(self, sec, fn):
        self.sec, self.fn, self.cancelled, self.daemon = sec, fn, False, False

    def start(self):
        pass

    def cancel(self):
        self.cancelled = True

    def fire(self):
        if not self.cancelled:
            self.fn()


class Recorder:
    def __init__(self):
        self.sent = []

    def publish(self, msg):
        self.sent.append(msg.data)


class FakeLogger:
    def __init__(self):
        self.warnings = []

    def warning(self, msg):
        self.warnings.append(msg)

    def info(self, msg):
        pass


def _no_reading(*a, **k):
    return None  # fallback mode: 1 burst/h, a 3600 s gap; nothing logged


@pytest.fixture
def burst_node(node_factory, tmp_path):
    """A node on a fake monotonic clock, its valve publishes and its timers captured."""
    t = [1000.0]
    timers = []

    def timer_factory(sec, fn):
        timers.append(ManualTimer(sec, fn))
        return timers[-1]
    v = GuardedValve(SimValve(), 120.0, timer_factory=timer_factory,
                     clock=lambda: t[0])
    n = node_factory(overlay=tmp_path / 'o.yaml', fetch_fn=_no_reading, valve=v,
                     now_mono=lambda: t[0])
    n._valve_pub = Recorder()
    log = FakeLogger()
    n.get_logger = lambda: log
    return n, t, timers, log


def test_burst_opens_through_control_tick(burst_node):
    n, t, _, _ = burst_node
    n.control_tick()
    assert not n.valve.inner.is_open
    t[0] += 3601.0
    n.control_tick()
    assert n.valve.inner.is_open and n._valve_pub.sent == [True]


def test_exception_mid_burst_closes_valve(burst_node, monkeypatch):
    n, t, _, _ = burst_node
    t[0] += 3601.0
    n.control_tick()
    assert n.valve.inner.is_open

    def boom(*a, **k):
        raise RuntimeError('rule bug')
    monkeypatch.setattr('fc2_core.fc2_node.decide', boom)
    t[0] += 1.0
    with pytest.raises(RuntimeError):
        n.control_tick()
    assert not n.valve.inner.is_open


def test_guard_trip_holds_valve_closed_until_scheduler_lets_go(burst_node):
    n, t, timers, log = burst_node
    t[0] += 3601.0
    n.control_tick()
    assert n.valve.inner.is_open
    timers[-1].fire()  # stuck burst: the guard closes the valve
    for _ in range(5):  # the scheduler still wants it open
        t[0] += 1.0
        n.control_tick()
        assert not n.valve.inner.is_open
    assert n._valve_pub.sent == [True, False]
    trips = [w for w in log.warnings if 'max-on' in w]
    assert len(trips) == 1
    assert len(timers) == 1  # never reopened with a fresh window

    t[0] += 60.0  # burst over: want goes False
    n.control_tick()
    assert not n.valve.inner.is_open
    t[0] += 3601.0  # next burst opens normally, then trips again
    n.control_tick()
    assert n.valve.inner.is_open and len(timers) == 2
    timers[-1].fire()
    t[0] += 1.0
    n.control_tick()
    assert not n.valve.inner.is_open
    assert n._valve_pub.sent[-2:] == [True, False]
    assert len([w for w in log.warnings if 'max-on' in w]) == 2


class FakeButton:
    def __init__(self):
        self.down = False

    def pressed(self):
        return self.down


@pytest.fixture
def button_node(node_factory, tmp_path):
    """burst_node plus a fake button and recorders on the manual-run and mode topics."""
    t = [1000.0]
    timers = []

    def timer_factory(sec, fn):
        timers.append(ManualTimer(sec, fn))
        return timers[-1]
    v = GuardedValve(SimValve(), 120.0, timer_factory=timer_factory,
                     clock=lambda: t[0])
    b = FakeButton()
    n = node_factory(overlay=tmp_path / 'o.yaml', fetch_fn=_no_reading, valve=v,
                     now_mono=lambda: t[0], button=b)
    n._valve_pub, n._manual_pub, n._mode_pub = Recorder(), Recorder(), Recorder()
    n.get_logger = lambda: FakeLogger()
    n.control_tick()
    return n, t, timers, b


def _runs(n):
    import json
    return [json.loads(s) for s in n._manual_pub.sent]


def _tick_until(n, t, end):
    while t[0] < end:
        t[0] += 1.0
        n.control_tick()


def test_no_button_without_a_pin(node_factory, tmp_path):
    n = node_factory(overlay=tmp_path / 'o.yaml')
    assert n.button is None


def test_short_press_opens_now_for_manual_pulse_sec(button_node):
    n, t, _, b = button_node
    b.down = True
    n.button_tick()
    t[0] += 0.2
    b.down = False
    n.button_tick()
    assert n.valve.inner.is_open and n._valve_pub.sent == [True]
    assert n._mode_pub.sent == [4]
    _tick_until(n, t, 1019.0)
    assert n.valve.inner.is_open
    _tick_until(n, t, 1021.0)
    assert not n.valve.inner.is_open
    [run] = _runs(n)
    assert run['presses'] == 1 and run['ended_by'] == 'timer'
    assert 20.0 <= run['duration_sec'] <= 21.0
    assert run['mode'] == 'fallback' and run['bursts_per_hour'] == 1.0
    assert run['joined_scheduled_burst'] is False
    assert run['since_last_burst_sec'] is None
    assert n._mode_pub.sent[-1] == 2  # back to the rule's mode (fallback)


def test_two_presses_give_forty_seconds(button_node):
    n, t, _, _ = button_node
    n.on_press('short')
    n.on_press('short')
    _tick_until(n, t, 1039.0)
    assert n.valve.inner.is_open
    _tick_until(n, t, 1041.0)
    assert not n.valve.inner.is_open
    assert _runs(n)[0]['presses'] == 2


def test_presses_cap_below_the_guard(button_node):
    n, t, timers, _ = button_node
    for _ in range(7):
        n.on_press('short')
    _tick_until(n, t, 1117.0)
    assert n.valve.inner.is_open
    _tick_until(n, t, 1119.0)
    assert not n.valve.inner.is_open and not n.valve.tripped
    assert _runs(n)[0]['presses'] == 7


def test_long_press_stops_a_scheduled_burst_and_keeps_the_schedule(button_node):
    n, t, _, _ = button_node
    t[0] = 4601.0
    n.control_tick()
    assert n.valve.inner.is_open
    n.on_press('long')
    assert not n.valve.inner.is_open
    assert _runs(n) == []  # nothing manual was running
    _tick_until(n, t, 8200.0)
    assert not n.valve.inner.is_open
    _tick_until(n, t, 8202.0)
    assert n.valve.inner.is_open


def test_press_during_a_burst_extends_it_and_long_press_ends_the_run(button_node):
    n, t, _, _ = button_node
    t[0] = 4601.0
    n.control_tick()
    t[0] += 10.0
    n.on_press('short')
    _tick_until(n, t, 4601.0 + 79.0)
    assert n.valve.inner.is_open
    n.on_press('long')
    assert not n.valve.inner.is_open
    [run] = _runs(n)
    assert run['ended_by'] == 'long_press' and run['joined_scheduled_burst'] is True
    assert run['since_last_burst_sec'] == 10.0


def test_guard_trip_ends_the_run_and_presses_are_ignored_until_closed(button_node):
    n, t, timers, _ = button_node
    n.on_press('short')
    timers[-1].fire()
    t[0] += 1.0
    n.control_tick()
    assert not n.valve.inner.is_open
    assert _runs(n)[0]['ended_by'] == 'guard'
    n.on_press('short')  # the scheduler is not open; the cut is over, so this opens
    assert n.valve.inner.is_open


def test_press_is_ignored_while_the_guard_holds_a_burst_shut(button_node):
    n, t, timers, _ = button_node
    t[0] = 4601.0
    n.control_tick()
    timers[-1].fire()
    t[0] += 1.0
    n.control_tick()
    n.on_press('short')
    assert not n.valve.inner.is_open and len(timers) == 1
    _tick_until(n, t, 4700.0)
    assert _runs(n) == []
