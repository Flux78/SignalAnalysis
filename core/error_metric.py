"""Gleitender Fehler zwischen dem Ausgang und der ungestörten Referenz."""

from collections import deque
from dataclasses import dataclass
from math import fsum


@dataclass(frozen=True)
class ErrorMetrics:
    sample_count: int
    mean_absolute_error: float
    relative_error_percent: float | None


class ErrorTracker:
    """Mittelwert und bezogener Fehler über die letzten window_samples Samples."""

    def __init__(self, window_samples: int):
        if window_samples <= 0:
            raise ValueError("Das Fehlerfenster muss mindestens ein Sample umfassen.")
        self._errors: deque[float] = deque(maxlen=window_samples)
        self._references: deque[float] = deque(maxlen=window_samples)

    def update(self, reference: float, output: float) -> None:
        self._errors.append(abs(output - reference))
        self._references.append(abs(reference))

    def result(self) -> ErrorMetrics | None:
        count = len(self._errors)
        if not count:
            return None
        error_sum = fsum(self._errors)
        reference_sum = fsum(self._references)
        mean_error = error_sum / count
        if reference_sum == 0:
            percentage = 0.0 if error_sum == 0 else None
        else:
            percentage = 100.0 * error_sum / reference_sum
        return ErrorMetrics(count, mean_error, percentage)
