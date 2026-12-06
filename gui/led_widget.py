"""Statusanzeige für den Tracker."""

from PySide6 import QtCore, QtGui, QtWidgets


class LedWidget(QtWidgets.QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._alarm = False
        self.setMinimumSize(120, 42)
        self.setAccessibleName("Trackerstatus: Grün")

    def set_alarm(self, alarm: bool):
        if alarm == self._alarm:
            return
        self._alarm = alarm
        self.setAccessibleName("Trackerstatus: Rot – Dirac erkannt" if alarm else "Trackerstatus: Grün – stabil")
        self.update()

    def paintEvent(self, event):
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        painter.setPen(QtGui.QPen(QtGui.QColor("#444444"), 1))
        painter.setBrush(QtGui.QColor("#e53935" if self._alarm else "#43a047"))
        painter.drawEllipse(QtCore.QRectF(4, 9, 24, 24))
        painter.setPen(self.palette().color(QtGui.QPalette.ColorRole.WindowText))
        painter.drawText(QtCore.QRect(36, 0, self.width() - 36, self.height()),
                         QtCore.Qt.AlignmentFlag.AlignVCenter,
                         "Rot – Alarm" if self._alarm else "Grün – stabil")
