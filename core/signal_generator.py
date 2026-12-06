"""Abtastung eines driftenden Sinussignals mit zufälligen Dirac-Stößen."""

from dataclasses import dataclass
import heapq
import math

import numpy as np


@dataclass
class SignalConfig:
    sample_rate: int = 500
    frequency: float = 1.0
    amplitude: float = 1.0
    drift: float = 0.2
    noise: float = 0.05
    modulation: str = "none"
    modulation_amplitude: float = 0.5
    modulation_frequency: float = 1.0
    impulse_rate: float = 0.5
    impulse_amplitude: float = 2.0
    impulse_delay: float = 0.0
    modulation_duty_cycle: float = 0.5


@dataclass(frozen=True)
class SignalSample:
    time: float
    reference: float
    value: float
    impulse: float


class SignalGenerator:
    """Die Referenz enthält dasselbe Rauschen wie das gestörte Signal."""

    def __init__(self, config: SignalConfig, seed: int | None = None):
        if config.sample_rate <= 0:
            raise ValueError("Die Abtastrate muss positiv sein.")
        self.config = config
        self._rng = np.random.default_rng(seed)
        self._index = 0
        self._phase = 0.0
        self._modulation_phase = 0.0
        self._pending: list[tuple[int, float]] = []

    def _modulation(self) -> float:
        shape = self.config.modulation
        if shape == "none":
            return 0.0
        if shape in ("triangle", "trapezoid"):
            value = 2.0 / math.pi * math.asin(math.sin(self._modulation_phase))
            if shape == "trapezoid":
                value = max(-1.0, min(1.0, 2.0 * value))
        elif shape in ("sawtooth", "sawtooth_down"):
            value = 2.0 * ((self._modulation_phase / math.tau + 0.5) % 1.0) - 1.0
            if shape == "sawtooth_down":
                value = -value
        elif shape == "sine":
            value = math.sin(self._modulation_phase)
        elif shape in ("square", "pulse"):
            high = self._modulation_phase / math.tau < self.config.modulation_duty_cycle
            value = 1.0 if high else (-1.0 if shape == "square" else 0.0)
        else:
            raise ValueError(f"Unbekannte Modulation: {shape}")
        return self.config.modulation_amplitude * value

    def next_sample(self) -> SignalSample:
        config = self.config
        dt = 1.0 / config.sample_rate
        time = self._index * dt
        frequency = max(0.0, config.frequency + config.drift * math.sin(2 * math.pi * time / 20.0))
        reference = (config.amplitude * math.sin(self._phase) + self._modulation()
                     + self._rng.normal(0.0, config.noise))
        self._phase += 2 * math.pi * frequency * dt
        self._modulation_phase = (self._modulation_phase + math.tau * config.modulation_frequency * dt) % math.tau

        events = self._rng.poisson(max(0.0, config.impulse_rate) * dt)
        delay_samples = round(max(0.0, config.impulse_delay) * config.sample_rate)
        for _ in range(events):
            heapq.heappush(self._pending, (self._index + delay_samples, config.impulse_amplitude))
        impulse = 0.0
        while self._pending and self._pending[0][0] <= self._index:
            impulse += heapq.heappop(self._pending)[1]

        self._index += 1
        return SignalSample(time, reference, reference + impulse, impulse)
