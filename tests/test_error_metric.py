import unittest

from core.error_metric import ErrorTracker
from core.signal_generator import SignalConfig, SignalGenerator
from core.slope_tracker import SlopeTracker, TrackerConfig


class ErrorTrackerTests(unittest.TestCase):
    def test_matching_values_produce_zero_error(self):
        tracker = ErrorTracker(window_samples=3)
        self.assertIsNone(tracker.result())
        for value in (-2, 0, 3):
            tracker.update(value, value)
        result = tracker.result()
        self.assertEqual(result.sample_count, 3)
        self.assertEqual(result.mean_absolute_error, 0)
        self.assertEqual(result.relative_error_percent, 0)

    def test_more_deviations_increase_mean_and_relative_error(self):
        def measure(outputs):
            tracker = ErrorTracker(window_samples=4)
            for output in outputs:
                tracker.update(2, output)
            return tracker.result()

        one_error = measure([2, 2, 1, 2])
        two_errors = measure([2, 1, 1, 2])
        self.assertEqual(one_error.mean_absolute_error, 0.25)
        self.assertEqual(one_error.relative_error_percent, 12.5)
        self.assertEqual(two_errors.mean_absolute_error, 0.5)
        self.assertEqual(two_errors.relative_error_percent, 25)

    def test_rolling_window_discards_old_deviations(self):
        tracker = ErrorTracker(window_samples=2)
        tracker.update(2, 0)
        tracker.update(2, 2)
        self.assertEqual(tracker.result().mean_absolute_error, 1)
        tracker.update(2, 2)
        self.assertEqual(tracker.result().mean_absolute_error, 0)
        self.assertEqual(tracker.result().relative_error_percent, 0)

    def test_zero_reference_has_no_percentage_when_output_differs(self):
        tracker = ErrorTracker(window_samples=1)
        tracker.update(0, 1)
        self.assertEqual(tracker.result().mean_absolute_error, 1)
        self.assertIsNone(tracker.result().relative_error_percent)
        tracker.update(0, 0)
        self.assertEqual(tracker.result().mean_absolute_error, 0)
        self.assertEqual(tracker.result().relative_error_percent, 0)

    def test_simulated_dirac_events_increase_output_error(self):
        def simulate(impulse_rate):
            config = SignalConfig(noise=0, drift=0, impulse_rate=impulse_rate)
            generator = SignalGenerator(config, seed=12)
            slope_tracker = SlopeTracker(TrackerConfig())
            error_tracker = ErrorTracker(window_samples=config.sample_rate * 10)
            for _ in range(config.sample_rate * 10):
                sample = generator.next_sample()
                output = slope_tracker.update(sample).output
                error_tracker.update(sample.reference, output)
            return error_tracker.result()

        without_impulses = simulate(0)
        with_impulses = simulate(3)
        self.assertEqual(without_impulses.mean_absolute_error, 0)
        self.assertGreater(with_impulses.mean_absolute_error, without_impulses.mean_absolute_error)


if __name__ == "__main__":
    unittest.main()
