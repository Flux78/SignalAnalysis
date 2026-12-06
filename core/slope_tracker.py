"""Referenzbasierter Steigungstracker mit stabilitätsabhängiger Rücksetzung."""

from collections import deque
from dataclasses import dataclass

from core.signal_generator import SignalSample


@dataclass
class TrackerConfig:
    window: float = 0.02
    slope_threshold: float = 30.0
    recovery_slope: float = 5.0
    recovery_deviation: float = 0.1
    recovery_time: float = 0.1


@dataclass(frozen=True)
class TrackerResult:
    time: float
    slope_difference: float
    deviation: float
    alarm: bool
    output: float


class SlopeTracker:
    def __init__(self, config: TrackerConfig):
        self.config = config
        self._history: deque[tuple[float, float]] = deque()
        self._alarm = False
        self._stable_since: float | None = None
        self._last_output: float | None = None

    def update(self, sample: SignalSample) -> TrackerResult:
        config = self.config
        if config.window <= 0:
            raise ValueError("Das Steigungsfenster muss positiv sein.")
        deviation = sample.value - sample.reference
        self._history.append((sample.time, deviation))
        # Der nächstgelegene ältere Wert erhält ein Fenster von mindestens window Sekunden.
        while len(self._history) > 2 and self._history[1][0] <= sample.time - config.window + 1e-12:
            self._history.popleft()
        old_time, old_deviation = self._history[0]
        elapsed = sample.time - old_time
        slope = (deviation - old_deviation) / elapsed if elapsed > 0 else 0.0

        if abs(slope) >= config.slope_threshold and elapsed > 0:
            self._alarm = True
            self._stable_since = None
        elif self._alarm:
            stable = abs(deviation) <= config.recovery_deviation and abs(slope) <= config.recovery_slope
            if not stable:
                self._stable_since = None
            elif self._stable_since is None:
                self._stable_since = sample.time
            if self._stable_since is not None and sample.time - self._stable_since + 1e-12 >= config.recovery_time:
                self._alarm = False
                self._stable_since = None
        if not self._alarm or self._last_output is None:
            self._last_output = sample.value
        return TrackerResult(sample.time, slope, deviation, self._alarm, self._last_output)
