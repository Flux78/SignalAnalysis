import os
import unittest
from unittest.mock import Mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6 import QtCore, QtTest, QtWidgets

from core.signal_generator import SignalSample
from gui.main_window import MainWindow


class GuiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

    def test_modulation_controls_and_output_plot(self):
        window = MainWindow()
        self.addCleanup(window.close)
        modulation = window.findChild(QtWidgets.QComboBox)
        modulation.setCurrentIndex(modulation.findData("triangle"))
        self.assertEqual(window.signal_config.modulation, "triangle")

        samples = []
        for index in range(100):
            reference = index * 0.01
            impulse = 2 if index == 1 else 0
            samples.append(SignalSample(index * 0.002, reference, reference + impulse, impulse))
        window.generator = Mock()
        window.generator.next_sample.side_effect = samples
        window._advance(len(samples))
        self.assertEqual(len(window.plots._outputs), len(samples))
        self.assertEqual(window.plots._outputs[1], samples[0].value)
        self.assertEqual(window.plots._outputs[-1], samples[-1].value)
        self.assertEqual(len(window.plots._output_curve.getData()[1]), len(samples))
        self.assertGreater(window.error_tracker.result().mean_absolute_error, 0)
        self.assertIn("%", window.error_label.text())

        window._reset()
        self.assertEqual(len(window.plots._outputs), 0)
        self.assertIsNone(window.error_tracker.result())
        self.assertIn("–", window.error_label.text())
        self.assertEqual(window.signal_config.modulation, "triangle")

    def test_displayed_error_uses_held_output_and_resets(self):
        window = MainWindow()
        self.addCleanup(window.close)
        window.generator = Mock()
        window.generator.next_sample.side_effect = [
            SignalSample(0.0, 1, 1, 0),
            SignalSample(0.002, 2, 4, 2),
        ]
        window._step()
        self.assertIn("0 | 0 %", window.error_label.text())
        window._step()
        self.assertTrue(window.tracker._alarm)
        self.assertEqual(window.error_tracker.result().mean_absolute_error, 0.5)
        self.assertIn("0.5 | 33.33 %", window.error_label.text())
        window._reset()
        self.assertEqual(window.error_label.text(), "Abbildungsfehler (10 s): –")

    def test_pause_keeps_controls_responsive_and_resume_continues(self):
        window = MainWindow()
        self.addCleanup(window.close)
        window.resize(1280, 720)
        window.show()
        QtTest.QTest.qWait(50)
        self.assertTrue(window.run_button.isVisible())
        self.assertTrue(window.modulation_combo.isVisible())
        self.assertFalse(window._timer.isActive())

        QtTest.QTest.mouseClick(window.run_button, QtCore.Qt.MouseButton.LeftButton)
        QtTest.QTest.qWait(150)
        self.assertTrue(window._timer.isActive())
        self.assertGreater(len(window.plots._times), 0)

        QtTest.QTest.mouseClick(window.run_button, QtCore.Qt.MouseButton.LeftButton)
        paused_count = len(window.plots._times)
        self.assertFalse(window._timer.isActive())
        self.assertTrue(window.step_button.isEnabled())
        window.modulation_combo.setFocus()
        QtTest.QTest.keyClick(window.modulation_combo, QtCore.Qt.Key.Key_Down)
        self.assertEqual(window.signal_config.modulation, "triangle")
        QtTest.QTest.keyClick(window.modulation_combo, QtCore.Qt.Key.Key_Down)
        self.assertEqual(window.signal_config.modulation, "sawtooth")
        event_processed = []
        QtCore.QTimer.singleShot(20, lambda: event_processed.append(True))
        QtTest.QTest.qWait(50)
        self.assertEqual(event_processed, [True])
        self.assertEqual(len(window.plots._times), paused_count)

        QtTest.QTest.mouseClick(window.step_button, QtCore.Qt.MouseButton.LeftButton)
        self.assertEqual(len(window.plots._times), paused_count + 1)
        QtTest.QTest.mouseClick(window.run_button, QtCore.Qt.MouseButton.LeftButton)
        QtTest.QTest.qWait(150)
        self.assertGreater(len(window.plots._times), paused_count + 1)

    def test_live_settings_remain_responsive_with_full_plot_buffer(self):
        window = MainWindow()
        self.addCleanup(window.close)
        window.show()
        QtTest.QTest.qWait(50)
        window._advance(window.signal_config.sample_rate * 10)
        previous_time = window.plots._times[-1]
        QtTest.QTest.mouseClick(window.run_button, QtCore.Qt.MouseButton.LeftButton)
        QtTest.QTest.qWait(300)

        QtTest.QTest.mouseClick(window.modulation_combo, QtCore.Qt.MouseButton.LeftButton)
        QtTest.QTest.keyClick(window.modulation_combo, QtCore.Qt.Key.Key_Down)
        QtTest.QTest.keyClick(window.modulation_combo, QtCore.Qt.Key.Key_Enter)
        self.assertEqual(window.signal_config.modulation, "triangle")
        window.modulation_frequency.setFocus()
        window.modulation_frequency.selectAll()
        decimal_point = window.modulation_frequency.locale().decimalPoint()
        QtTest.QTest.keyClicks(window.modulation_frequency, f"2{decimal_point}5")
        QtTest.QTest.keyClick(window.modulation_frequency, QtCore.Qt.Key.Key_Enter)
        QtTest.QTest.qWait(250)
        self.assertEqual(window.signal_config.modulation_frequency, 2.5)
        self.assertGreater(window.plots._times[-1], previous_time)
        self.assertTrue(window._running)
        for shape in ("sawtooth_down", "sine", "square", "pulse", "trapezoid"):
            window.modulation_combo.setCurrentIndex(window.modulation_combo.findData(shape))
            self.assertEqual(window.signal_config.modulation, shape)
            self.assertEqual(window.modulation_duty.isEnabled(), shape in ("square", "pulse"))
            if shape in ("square", "pulse"):
                window.modulation_duty.setValue(25)
                self.assertEqual(window.signal_config.modulation_duty_cycle, 0.25)
        QtTest.QTest.mouseClick(window.run_button, QtCore.Qt.MouseButton.LeftButton)
        self.assertFalse(window._running)

    def test_plot_interval_stabilizes_and_recovers_after_sustained_load(self):
        window = MainWindow()
        self.addCleanup(window.close)
        for _ in range(100):
            window._adjust_plot_interval(0.04)
        self.assertGreaterEqual(window._plot_interval, 0.04)
        self.assertLess(window._plot_interval, 0.1)
        for _ in range(100):
            window._adjust_plot_interval(0.016)
        self.assertAlmostEqual(window._plot_interval, 1.0 / 60.0)
