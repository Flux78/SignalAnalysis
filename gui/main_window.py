"""Steuerung der Simulation und der Qt-Oberfläche."""

import time

from PySide6 import QtCore, QtWidgets

from core.error_metric import ErrorTracker
from core.signal_generator import SignalConfig, SignalGenerator
from core.slope_tracker import SlopeTracker, TrackerConfig
from gui.led_widget import LedWidget
from gui.plots_widget import PlotsWidget


class MainWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Signal- und Dirac-Tracker")
        self.resize(1280, 850)
        self.signal_config = SignalConfig()
        self.tracker_config = TrackerConfig()
        self.generator = SignalGenerator(self.signal_config)
        self.tracker = SlopeTracker(self.tracker_config)
        self._history_seconds = 10
        self.error_tracker = ErrorTracker(self.signal_config.sample_rate * self._history_seconds)
        self._running = False
        self._last_tick = time.perf_counter()
        self._fraction = 0.0
        self._plot_interval = 1.0 / 60.0
        self._next_plot = 0.0
        self._plot_just_updated = False

        central = QtWidgets.QWidget()
        self.setCentralWidget(central)
        layout = QtWidgets.QHBoxLayout(central)
        self.plots = PlotsWidget(self.signal_config.sample_rate, seconds=self._history_seconds)
        layout.addWidget(self.plots, 1)

        sidebar = QtWidgets.QWidget()
        sidebar.setMinimumWidth(330)
        sidebar.setMaximumWidth(440)
        sidebar_layout = QtWidgets.QVBoxLayout(sidebar)
        self.led = LedWidget()
        sidebar_layout.addWidget(self.led)
        self.error_label = QtWidgets.QLabel("Abbildungsfehler (10 s): –")
        self.error_label.setWordWrap(True)
        self.error_label.setToolTip(
            "Mittlerer absoluter Unterschied zwischen Ausgang und Referenz über die letzten 10 Sekunden. "
            "Der Prozentwert bezieht sich auf die mittlere absolute Referenzamplitude."
        )
        sidebar_layout.addWidget(self.error_label)
        self.run_state = QtWidgets.QLabel("Pausiert – Einstellungen sind weiterhin bedienbar")
        self.run_state.setWordWrap(True)
        sidebar_layout.addWidget(self.run_state)
        buttons = QtWidgets.QHBoxLayout()
        self.run_button = QtWidgets.QPushButton("Start")
        self.run_button.clicked.connect(self._toggle_running)
        buttons.addWidget(self.run_button)
        self.step_button = QtWidgets.QPushButton("Einzelschritt")
        self.step_button.setToolTip("Erzeugt im pausierten Zustand ein Sample")
        self.step_button.clicked.connect(self._step)
        buttons.addWidget(self.step_button)
        reset_button = QtWidgets.QPushButton("Zurücksetzen")
        reset_button.clicked.connect(self._reset)
        buttons.addWidget(reset_button)
        sidebar_layout.addLayout(buttons)

        modulation_form = self._group(sidebar_layout, "Additive Modulation")
        self.modulation_combo = QtWidgets.QComboBox()
        self.modulation_combo.addItem("Keine", "none")
        self.modulation_combo.addItem("Dreieck", "triangle")
        self.modulation_combo.addItem("Sägezahn (steigend)", "sawtooth")
        self.modulation_combo.addItem("Sägezahn (fallend)", "sawtooth_down")
        self.modulation_combo.addItem("Sinus", "sine")
        self.modulation_combo.addItem("Rechteck", "square")
        self.modulation_combo.addItem("Puls", "pulse")
        self.modulation_combo.addItem("Trapez", "trapezoid")
        modulation_form.addRow("Form", self.modulation_combo)
        self._number(modulation_form, "Amplitude", self.signal_config, "modulation_amplitude", 0, 20, 0.1)
        self.modulation_frequency = self._number(
            modulation_form, "Frequenz", self.signal_config, "modulation_frequency", 0.01, 20, 0.1, " Hz"
        )
        self.modulation_duty = QtWidgets.QDoubleSpinBox()
        self.modulation_duty.setRange(1, 99)
        self.modulation_duty.setSingleStep(5)
        self.modulation_duty.setDecimals(0)
        self.modulation_duty.setSuffix(" %")
        self.modulation_duty.setValue(self.signal_config.modulation_duty_cycle * 100)
        self.modulation_duty.setToolTip("Anteil der Periode auf dem hohen Pegel bei Rechteck und Puls")
        self.modulation_duty.valueChanged.connect(
            lambda value: self._set_config(self.signal_config, "modulation_duty_cycle", value / 100)
        )
        modulation_form.addRow("Tastgrad", self.modulation_duty)
        self.modulation_combo.currentIndexChanged.connect(self._set_modulation)
        self._set_modulation()

        panel = QtWidgets.QWidget()
        controls = QtWidgets.QVBoxLayout(panel)
        signal_form = self._group(controls, "Signal")
        self._number(signal_form, "Frequenz", self.signal_config, "frequency", 0.01, 20, 0.1, " Hz")
        self._number(signal_form, "Amplitude", self.signal_config, "amplitude", 0, 20, 0.1)
        self._number(signal_form, "Frequenzdrift", self.signal_config, "drift", 0, 10, 0.05, " Hz")
        self._number(signal_form, "Rauschen (σ)", self.signal_config, "noise", 0, 5, 0.01)
        self._number(signal_form, "Dirac-Häufigkeit", self.signal_config, "impulse_rate", 0, 50, 0.1, " /s")
        self._number(signal_form, "Dirac-Amplitude", self.signal_config, "impulse_amplitude", -20, 20, 0.1)
        self._number(signal_form, "Dirac-Verzögerung", self.signal_config, "impulse_delay", 0, 10, 0.01, " s")

        tracker_form = self._group(controls, "Tracker")
        self._number(tracker_form, "Steigungsfenster", self.tracker_config, "window", 0.002, 2, 0.01, " s", 3)
        self._number(tracker_form, "Alarmschwelle |Δ Steigung|", self.tracker_config, "slope_threshold", 0.01, 10000, 1, " /s")
        self._number(tracker_form, "Recovery |Δ Steigung|", self.tracker_config, "recovery_slope", 0, 10000, 1, " /s")
        self._number(tracker_form, "Recovery |Δ Signal|", self.tracker_config, "recovery_deviation", 0, 20, 0.01)
        self._number(tracker_form, "Recovery-Dauer", self.tracker_config, "recovery_time", 0, 10, 0.05, " s")

        display_form = self._group(controls, "Anzeige")
        duration = QtWidgets.QDoubleSpinBox()
        duration.setRange(0.5, 10)
        duration.setSingleStep(0.5)
        duration.setSuffix(" s")
        duration.setValue(10)
        duration.valueChanged.connect(self.plots.set_window_seconds)
        display_form.addRow("Zeitfenster", duration)

        controls.addStretch()
        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(panel)
        sidebar_layout.addWidget(scroll, 1)
        layout.addWidget(sidebar)

        self._timer = QtCore.QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)
        self.plots.refresh(self.tracker_config.slope_threshold)

    @staticmethod
    def _group(layout, title):
        group = QtWidgets.QGroupBox(title)
        form = QtWidgets.QFormLayout(group)
        layout.addWidget(group)
        return form

    def _number(self, form, label, config, name, minimum, maximum, step, suffix="", decimals=2):
        field = QtWidgets.QDoubleSpinBox()
        field.setDecimals(decimals)
        field.setRange(minimum, maximum)
        field.setSingleStep(step)
        field.setSuffix(suffix)
        field.setValue(getattr(config, name))
        field.valueChanged.connect(lambda value: self._set_config(config, name, value))
        form.addRow(label, field)
        return field

    def _set_config(self, config, name, value):
        setattr(config, name, value)
        if name == "slope_threshold":
            self.plots.refresh(value)

    def _set_modulation(self):
        shape = self.modulation_combo.currentData()
        self._set_config(self.signal_config, "modulation", shape)
        self.modulation_duty.setEnabled(shape in ("square", "pulse"))

    def _toggle_running(self):
        self._running = not self._running
        self._last_tick = time.perf_counter()
        if self._running:
            self._timer.start()
        else:
            self._timer.stop()
        self.run_button.setText("Pause" if self._running else "Start")
        self.run_state.setText("Simulation läuft" if self._running else "Pausiert – Einstellungen sind weiterhin bedienbar")
        self.step_button.setEnabled(not self._running)

    def _advance(self, count, refresh=True):
        result = None
        for _ in range(count):
            sample = self.generator.next_sample()
            result = self.tracker.update(sample)
            self.error_tracker.update(sample.reference, result.output)
            self.plots.append(sample, result)
        if result is not None:
            self.led.set_alarm(result.alarm)
            if refresh:
                self._refresh_display()

    def _refresh_display(self):
        self.plots.refresh(self.tracker_config.slope_threshold)
        metrics = self.error_tracker.result()
        if metrics is None:
            self.error_label.setText("Abbildungsfehler (10 s): –")
            return
        relative = "–" if metrics.relative_error_percent is None else f"{metrics.relative_error_percent:.4g} %"
        self.error_label.setText(f"Abbildungsfehler (10 s): {metrics.mean_absolute_error:.4g} | {relative}")

    def _step(self):
        if not self._running:
            self._advance(1)

    def _reset(self):
        self.generator = SignalGenerator(self.signal_config)
        self.tracker = SlopeTracker(self.tracker_config)
        self.error_tracker = ErrorTracker(self.signal_config.sample_rate * self._history_seconds)
        self._fraction = 0.0
        self._last_tick = time.perf_counter()
        self._next_plot = 0.0
        self._plot_just_updated = False
        self.plots.clear()
        self._refresh_display()
        self.led.set_alarm(False)

    def _adjust_plot_interval(self, elapsed):
        if elapsed > 0.025:
            # Eine anhaltende Verzögerung soll das Intervall stabilisieren, nicht
            # bei jedem Frame weiter vergrößern. Der Spielraum hält die GUI bedienbar.
            self._plot_interval = min(2.0, max(1.0 / 60.0, self._plot_interval * 0.8, elapsed * 1.5))
        elif elapsed < 0.020:
            self._plot_interval = max(1.0 / 60.0, self._plot_interval * 0.95)

    def _tick(self):
        now = time.perf_counter()
        elapsed = now - self._last_tick
        self._last_tick = now
        if not self._running:
            return
        if self._plot_just_updated:
            self._plot_just_updated = False
            # Das Zeichnen erfolgt nach dem Timer-Callback. Verzögerte Timer-Ticks
            # zeigen an, dass die Oberfläche für die Zielrate zu stark ausgelastet ist.
            self._adjust_plot_interval(elapsed)
        # Längere Unterbrechungen werden nicht mit unbeschränkt vielen Samples nachgeholt.
        self._fraction += min(elapsed, 0.25) * self.signal_config.sample_rate
        count = int(self._fraction)
        self._fraction -= count
        if count:
            self._advance(count, refresh=False)
            if now >= self._next_plot:
                self._refresh_display()
                self._plot_just_updated = True
                self._next_plot = time.perf_counter() + self._plot_interval
