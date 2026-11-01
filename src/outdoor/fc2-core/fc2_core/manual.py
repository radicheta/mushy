"""Manual sprinkler button: press detection and manual-run timing (no ROS imports)."""
from typing import Optional

MIN_PRESS_SEC = 0.1  # shorter is cable noise, not a finger
LONG_PRESS_SEC = 2.0  # held this long = stop the water


class PressDetector:
    """Turns pin samples into 'short' (on release) and 'long' (while held) events."""

    def __init__(self):
        self._down_since: Optional[float] = None
        self._long_fired = False

    def sample(self, now: float, pressed: bool) -> Optional[str]:
        if pressed:
            if self._down_since is None:
                self._down_since = now
                self._long_fired = False
            elif not self._long_fired and now - self._down_since >= LONG_PRESS_SEC:
                self._long_fired = True
                return 'long'
            return None
        if self._down_since is None:
            return None
        held = now - self._down_since
        self._down_since = None
        if not self._long_fired and held >= MIN_PRESS_SEC:
            return 'short'
        return None


class ManualRuns:
    """When the button wants the valve open, and the record of each run."""

    def __init__(self):
        self.until = float('-inf')
        self._run: Optional[dict] = None
        self._started = 0.0

    @property
    def active(self) -> bool:
        return self._run is not None

    def wants(self, now: float) -> bool:
        return now < self.until

    def press(self, now: float, *, pulse_sec: float, cap_until: float,
              base_until: float, context: dict) -> bool:
        """Add pulse_sec, never past cap_until. False if the press added nothing."""
        if self._run is None:
            self._started = now
            self._run = {'presses': 0, 'joined_scheduled_burst': base_until > now,
                         **context}
        self._run['presses'] += 1
        new = min(max(self.until, base_until, now) + pulse_sec, cap_until)
        if new <= max(self.until, now):
            return False
        self.until = new
        return True

    def finish(self, now: float, ended_by: str) -> Optional[dict]:
        """End the run ('timer' | 'long_press' | 'guard'); its record, or None if none."""
        if self._run is None:
            return None
        rec = {'duration_sec': now - self._started, 'ended_by': ended_by, **self._run}
        self._run = None
        self.until = float('-inf')
        return rec
