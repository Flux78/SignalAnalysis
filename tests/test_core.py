import unittest

from core.signal_generator import SignalConfig, SignalGenerator, SignalSample
from core.slope_tracker import SlopeTracker, TrackerConfig


class SignalGeneratorTests(unittest.TestCase):
    def test_seeded_events_are_reproducible_and_delayed(self):
        immediate = SignalGenerator(SignalConfig(sample_rate=100, impulse_rate=10, impulse_delay=0), seed=4)
        delayed = SignalGenerator(SignalConfig(sample_rate=100, impulse_rate=10, impulse_delay=0.03), seed=4)
        first = [immediate.next_sample() for _ in range(300)]
        second = [delayed.next_sample() for _ in range(300)]
        self.assertTrue(any(sample.impulse for sample in first))
        self.assertEqual([sample.reference for sample in first], [sample.reference for sample in second])
        self.assertEqual([sample.impulse for sample in first[:-3]], [sample.impulse for sample in second[3:]])
        self.assertTrue(all(sample.value == sample.reference + sample.impulse for sample in second))

    def test_zero_rate_produces_no_impulses(self):
        generator = SignalGenerator(SignalConfig(impulse_rate=0), seed=1)
        self.assertTrue(all(generator.next_sample().impulse == 0 for _ in range(1000)))

    def test_additive_modulation_shapes_and_reference(self):
        expected = {
            "none": [0, 0, 0, 0, 0],
            "triangle": [0, 2, 0, -2, 0],
            "sawtooth": [0, 1, -2, -1, 0],
            "sawtooth_down": [0, -1, 2, 1, 0],
            "sine": [0, 2, 0, -2, 0],
            "square": [2, 2, -2, -2, 2],
            "pulse": [2, 2, 0, 0, 2],
            "trapezoid": [0, 2, 0, -2, 0],
        }
        for shape, values in expected.items():
            with self.subTest(shape=shape):
                config = SignalConfig(sample_rate=4, amplitude=0, noise=0, impulse_rate=0,
                                      modulation=shape, modulation_amplitude=2, modulation_frequency=1)
                generator = SignalGenerator(config, seed=1)
                for expected_value in values:
                    sample = generator.next_sample()
                    self.assertAlmostEqual(sample.reference, expected_value)
                    self.assertAlmostEqual(sample.value, expected_value)

    def test_modulation_is_added_to_sine(self):
        config = SignalConfig(sample_rate=4, frequency=1, amplitude=1, drift=0, noise=0,
                              impulse_rate=0, modulation="triangle", modulation_amplitude=2)
        generator = SignalGenerator(config, seed=1)
        generator.next_sample()
        self.assertAlmostEqual(generator.next_sample().value, 3)

    def test_square_and_pulse_use_configured_duty_cycle(self):
        for shape, low in (("square", -2), ("pulse", 0)):
            for duty, high_samples in ((0.25, 2), (0.75, 6)):
                with self.subTest(shape=shape, duty=duty):
                    config = SignalConfig(sample_rate=8, amplitude=0, noise=0, impulse_rate=0,
                                          modulation=shape, modulation_amplitude=2,
                                          modulation_frequency=1, modulation_duty_cycle=duty)
                    generator = SignalGenerator(config, seed=1)
                    values = [generator.next_sample().value for _ in range(8)]
                    self.assertEqual(values, [2] * high_samples + [low] * (8 - high_samples))

    def test_trapezoid_has_ramps_and_flat_peaks(self):
        config = SignalConfig(sample_rate=16, amplitude=0, noise=0, impulse_rate=0,
                              modulation="trapezoid", modulation_amplitude=2, modulation_frequency=1)
        generator = SignalGenerator(config, seed=1)
        values = [generator.next_sample().value for _ in range(16)]
        expected = [0, 1, 2, 2, 2, 2, 2, 1, 0, -1, -2, -2, -2, -2, -2, -1]
        for value, wanted in zip(values, expected):
            self.assertAlmostEqual(value, wanted)


class SlopeTrackerTests(unittest.TestCase):
    def test_alarm_and_recovery_after_stable_window(self):
        tracker = SlopeTracker(TrackerConfig(window=0.02, slope_threshold=30,
                                             recovery_slope=5, recovery_deviation=0.1,
                                             recovery_time=0.03))
        def update(index, deviation):
            reference = index * 0.3
            return tracker.update(SignalSample(index * 0.01, reference, reference + deviation, deviation))

        self.assertFalse(update(0, 0).alarm)
        self.assertFalse(update(1, 0).alarm)
        self.assertTrue(update(2, 2).alarm)
        self.assertTrue(update(3, 0).alarm)
        self.assertTrue(update(4, 0).alarm)
        self.assertTrue(update(5, 0).alarm)
        self.assertTrue(update(6, 0).alarm)
        self.assertTrue(update(7, 0).alarm)
        self.assertFalse(update(8, 0).alarm)

    def test_recovery_requires_both_signal_and_slope_to_be_stable(self):
        tracker = SlopeTracker(TrackerConfig(window=0.01, slope_threshold=10,
                                             recovery_slope=2, recovery_deviation=0.1,
                                             recovery_time=0.02))
        def update(time, deviation):
            return tracker.update(SignalSample(time, 0, deviation, 0))

        update(0, 0)
        self.assertTrue(update(0.01, 1).alarm)
        for index in range(2, 10):
            self.assertTrue(update(index * 0.01, 1).alarm)
        self.assertTrue(update(0.10, 0).alarm)
        self.assertTrue(update(0.11, 0).alarm)
        self.assertTrue(update(0.12, 0).alarm)
        self.assertFalse(update(0.13, 0).alarm)

    def test_shared_reference_does_not_trigger_alarm(self):
        for shape in ("none", "triangle", "sawtooth", "sawtooth_down", "sine", "square", "pulse", "trapezoid"):
            with self.subTest(shape=shape):
                generator = SignalGenerator(SignalConfig(impulse_rate=0, noise=2, modulation=shape), seed=7)
                tracker = SlopeTracker(TrackerConfig())
                self.assertTrue(all(not tracker.update(generator.next_sample()).alarm for _ in range(1000)))

    def test_output_holds_last_accepted_value_until_recovery(self):
        tracker = SlopeTracker(TrackerConfig(window=0.02, slope_threshold=30,
                                             recovery_slope=5, recovery_deviation=0.1,
                                             recovery_time=0.03))
        results = []
        for index in range(9):
            reference = index * 0.3
            impulse = 2 if index == 2 else 0
            results.append(tracker.update(SignalSample(index * 0.01, reference, reference + impulse, impulse)))
        self.assertAlmostEqual(results[1].output, 0.3)
        for result in results[2:8]:
            self.assertTrue(result.alarm)
            self.assertAlmostEqual(result.output, 0.3)
        self.assertFalse(results[8].alarm)
        self.assertAlmostEqual(results[8].output, 2.4)


if __name__ == "__main__":
    unittest.main()
