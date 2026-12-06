"""Zeitlich gekoppelte Diagramme mit begrenztem Datenpuffer."""

from collections import deque

import numpy as np
import pyqtgraph as pg
from PySide6 import QtWidgets

from core.signal_generator import SignalSample
from core.slope_tracker import TrackerResult


class PlotsWidget(QtWidgets.QWidget):
    def __init__(self, sample_rate: int, seconds: int = 10, parent=None):
        super().__init__(parent)
        capacity = sample_rate * seconds
        self._times = deque(maxlen=capacity)
        self._values = deque(maxlen=capacity)
        self._reference = deque(maxlen=capacity)
        self._outputs = deque(maxlen=capacity)
        self._slopes = deque(maxlen=capacity)
        self._alarms = deque(maxlen=capacity)
        self._seconds = seconds

        layout = QtWidgets.QVBoxLayout(self)
        self._signal = pg.PlotWidget(title="Signal und ungestörte Referenz")
        self._output = pg.PlotWidget(title="Resultierende Kurve: letzter Wert wird bei Alarm gehalten")
        self._slope = pg.PlotWidget(title="Steigungsabweichung")
        self._status = pg.PlotWidget(title="Trackerstatus")
        for plot in (self._signal, self._output, self._slope, self._status):
            plot.showGrid(x=True, y=True, alpha=0.25)
            plot.setMouseEnabled(x=False, y=False)
            plot.setClipToView(True)
            plot.setDownsampling(auto=True, mode="peak")
            layout.addWidget(plot)
        self._output.setXLink(self._signal)
        self._slope.setXLink(self._signal)
        self._status.setXLink(self._signal)
        self._signal.setLabel("left", "Amplitude")
        self._output.setLabel("left", "Amplitude")
        self._slope.setLabel("left", "Δ Steigung", units="1/s")
        self._status.setLabel("left", "Alarm")
        self._status.setLabel("bottom", "Zeit", units="s")
        self._status.setYRange(-0.15, 1.15, padding=0)
        self._signal.addLegend()
        self._signal_curve = self._signal.plot(pen=pg.mkPen("#42a5f5", width=1), name="Signal")
        self._reference_curve = self._signal.plot(pen=pg.mkPen("#cccccc", width=1), name="Referenz")
        self._output.addLegend()
        self._input_comparison_curve = self._output.plot(pen=pg.mkPen("#42a5f5", width=1), name="Eingang")
        self._output_curve = self._output.plot(pen=pg.mkPen("#66bb6a", width=1), name="Ausgang")
        self._slope_curve = self._slope.plot(pen=pg.mkPen("#ffca28", width=1))
        self._status_curve = self._status.plot(pen=pg.mkPen("#ef5350", width=1))
        self._upper_threshold = pg.InfiniteLine(angle=0, pen=pg.mkPen("#ef5350", style=pg.QtCore.Qt.PenStyle.DashLine))
        self._lower_threshold = pg.InfiniteLine(angle=0, pen=pg.mkPen("#ef5350", style=pg.QtCore.Qt.PenStyle.DashLine))
        self._slope.addItem(self._upper_threshold)
        self._slope.addItem(self._lower_threshold)

    def append(self, sample: SignalSample, result: TrackerResult):
        self._times.append(sample.time)
        self._values.append(sample.value)
        self._reference.append(sample.reference)
        self._outputs.append(result.output)
        self._slopes.append(result.slope_difference)
        self._alarms.append(int(result.alarm))

    def clear(self):
        for buffer in (self._times, self._values, self._reference, self._outputs, self._slopes, self._alarms):
            buffer.clear()
        self.refresh(0)

    def refresh(self, threshold: float):
        times = np.asarray(self._times)
        self._signal_curve.setData(times, np.asarray(self._values))
        self._reference_curve.setData(times, np.asarray(self._reference))
        self._input_comparison_curve.setData(times, np.asarray(self._values))
        self._output_curve.setData(times, np.asarray(self._outputs))
        self._slope_curve.setData(times, np.asarray(self._slopes))
        self._status_curve.setData(times, np.asarray(self._alarms))
        self._upper_threshold.setValue(threshold)
        self._lower_threshold.setValue(-threshold)
        if len(times):
            right = max(self._seconds, times[-1])
            self._signal.setXRange(right - self._seconds, right, padding=0)

    def set_window_seconds(self, seconds: float):
        self._seconds = seconds
        if self._times:
            right = max(self._seconds, self._times[-1])
            self._signal.setXRange(right - self._seconds, right, padding=0)
