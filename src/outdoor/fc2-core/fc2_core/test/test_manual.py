from fc2_core.manual import LONG_PRESS_SEC, ManualRuns, PressDetector

NEG = float('-inf')


def feed(d, samples):
    """samples: (t, pressed) pairs; returns the events in order."""
    return [e for t, p in samples if (e := d.sample(t, p))]


def test_short_press_fires_on_release():
    d = PressDetector()
    assert feed(d, [(0.0, True), (0.3, True)]) == []
    assert d.sample(0.4, False) == 'short'


def test_spike_shorter_than_100ms_is_ignored():
    d = PressDetector()
    assert feed(d, [(0.0, True), (0.06, False)]) == []


def test_long_press_fires_once_while_held_and_not_again_on_release():
    d = PressDetector()
    evs = feed(d, [(0.0, True), (1.9, True), (LONG_PRESS_SEC, True),
                   (3.0, True), (3.1, False)])
    assert evs == ['long']


def test_idle_line_is_quiet():
    d = PressDetector()
    assert feed(d, [(t / 10, False) for t in range(50)]) == []


CTX = {'mode': 'weather', 'bursts_per_hour': 2.5, 'since_last_burst_sec': 900.0}


def press(m, now, cap_until=1e9, base_until=NEG, pulse=20.0):
    return m.press(now, pulse_sec=pulse, cap_until=cap_until,
                   base_until=base_until, context=CTX)


def test_each_press_adds_a_pulse():
    m = ManualRuns()
    assert press(m, 0.0) and m.until == 20.0
    assert press(m, 5.0) and m.until == 40.0
    assert m.wants(39.0) and not m.wants(40.0)


def test_press_after_a_run_ended_starts_from_now():
    m = ManualRuns()
    press(m, 0.0)
    m.finish(20.0, 'timer')
    press(m, 100.0)
    assert m.until == 120.0


def test_press_during_a_scheduled_burst_extends_it():
    m = ManualRuns()
    press(m, 10.0, base_until=60.0)
    assert m.until == 80.0


def test_cap_clamps_then_ignores():
    m = ManualRuns()
    for t in range(5):
        assert press(m, float(t), cap_until=118.0)
    assert m.until == 100.0
    assert press(m, 6.0, cap_until=118.0) and m.until == 118.0
    assert not press(m, 7.0, cap_until=118.0) and m.until == 118.0


def test_finish_returns_the_record_and_resets():
    m = ManualRuns()
    press(m, 0.0, base_until=30.0)
    press(m, 1.0)
    press(m, 2.0, cap_until=50.0)  # ignored at the cap, still counted
    rec = m.finish(50.0, 'timer')
    assert rec == {'duration_sec': 50.0, 'presses': 3, 'ended_by': 'timer',
                   'joined_scheduled_burst': True, **CTX}
    assert not m.active and not m.wants(50.0)
    assert m.finish(51.0, 'timer') is None


def test_context_is_taken_at_the_first_press():
    m = ManualRuns()
    press(m, 0.0)
    m.press(1.0, pulse_sec=20.0, cap_until=1e9, base_until=NEG,
            context={**CTX, 'mode': 'raining'})
    assert m.finish(2.0, 'long_press')['mode'] == 'weather'
