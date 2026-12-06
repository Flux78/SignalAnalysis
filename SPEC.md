# SPEC.md – Dynamic Signal Generator & Real-Time Slope/Dirac Tracker

## 1. Projektübersicht & Zielsetzung
Entwicklung einer lokalen Python-Desktop-Anwendung mit Echtzeit-Oszilloskop-GUI zur Simulation dynamischer Signale (driftender Sinus + Rauschen + verzögerte Dirac-Stöße) und deren Auswertung über einen konfigurierbaren Steigungs-Tracker (Gradient Detector) mit visueller Status-Signalisierung (Grün/Rot-LED).

Die Eingangskurve kann durch konfigurierbare additive Kurvenmuster verändert werden. Bei erkanntem Dirac-Stoß hält der Ausgang den letzten akzeptierten Eingangswert bis zur Erholung. Die resultierende Kurve wird in der GUI dargestellt.

---

## 2. Technologie-Stack
* **Sprache:** Python 3.10+
* **GUI-Framework:** `PySide6` (oder `PyQt6`)
* **Plotting-Engine:** `pyqtgraph`; angestrebt werden bis zu 60 FPS und Hardwarebeschleunigung, soweit verfügbar. Bei hoher Last hat die Bedienbarkeit Vorrang vor einer festen Bildrate. Die aktuelle Implementierung verwendet die Qt-Standarddarstellung; eine aktivierte Hardwarebeschleunigung ist noch nicht nachgewiesen.
* **Numerik:** `numpy`
* **Abhängigkeiten:** Minimalistisch halten (`PySide6-Essentials`, `pyqtgraph`, `numpy`), keine schweren Web-Frameworks.

---

## 3. Architektur & Dateistruktur
Strikte Trennung zwischen Signal-Logik, Tracker-Logik und GUI (MVC-ähnlich, damit Signal- und Tracker-Klassen deterministisch und unabhängig testbar sind):

```text
signal_dirac_tracker/
├── SPEC.md                  # Anforderungen
├── README.md                # Einstieg und Konzeptdarstellung
├── documentation.md         # Bedienung und Grobarchitektur
├── LICENSE                  # MIT-Lizenz für den Projektcode
├── Concept.jpg              # Konzeptbild
├── Screenshot.png           # Screenshot der laufenden Anwendung
├── .gitignore               # Lokale und generierte Dateien ausschließen
├── requirements.txt
├── main.py                  # Einstiegspunkt und Qt-Event-Loop
├── core/
│   ├── __init__.py
│   ├── error_metric.py      # Gleitender Fehler zwischen Ausgang und Referenz
│   ├── signal_generator.py  # Signal-, Drift-, Modulations-, Rausch- und Dirac-Logik
│   └── slope_tracker.py     # Fenster-Abtastung, Steigung, Threshold & Recovery-State-Machine
├── gui/
│   ├── __init__.py
│   ├── main_window.py       # Hauptfenster, Timer-Steuerung und Bedienelemente
│   ├── plots_widget.py      # 4 synchronisierte PyQtGraph-Plots
│   └── led_widget.py        # Custom QWidget für Status-Lampen (Grün / Rot)
└── tests/                   # Tests für Kernlogik und GUI
```

## 4. Signalerzeugung

* Das Eingangssignal besteht aus einem driftenden Sinus, optionaler additiver Modulation, Rauschen und Dirac-Stößen. Die Abtastrate beträgt derzeit 500 Samples/s.
* Frequenz, Amplitude, Frequenzdrift und Rauschstärke sind einstellbar. Als additive Modulation stehen **Keine**, **Sinus**, **Dreieck**, steigender und fallender **Sägezahn**, **Rechteck**, **Puls** und **Trapez** mit eigener Amplitude und Frequenz zur Auswahl. Bei Rechteck und Puls ist der Tastgrad einstellbar.
* Dirac-Stöße werden zufällig erzeugt; die mittlere Häufigkeit pro Sekunde, Amplitude und Verzögerung sind einstellbar. Sie werden als einzelne Samples modelliert. Der aktuelle Generator verwendet einen Poisson-Prozess und rundet die Verzögerung auf Samples.
* Die ungestörte Referenz enthält Sinus, Modulation und dasselbe Rauschen, aber keine Dirac-Stöße. Sie ist im Simulator bekannt und wird dem Tracker übergeben.

## 5. Tracker und Ausgang

* Der Tracker berechnet die Steigung der Differenz zwischen Eingang und Referenz über ein einstellbares Zeitfenster. Erreicht oder überschreitet deren Betrag die konfigurierbare Alarmschwelle, zeigt die LED Rot.
* Die Rückkehr zu Grün erfolgt, wenn die absoluten Abweichungen von Signal und Steigung während einer einstellbaren Recovery-Dauer ununterbrochen innerhalb ihrer jeweiligen Grenzwerte liegen.
* Bei Grün übernimmt der Ausgang das Eingangssample. Ab dem alarmauslösenden Sample hält er während Alarm und Recovery den zuletzt akzeptierten Eingangswert. Beim ersten grünen Sample übernimmt er wieder den aktuellen Eingangswert. Das erste Sample wird mangels vorheriger Steigungsmessung übernommen.
* Die Erkennung ist abhängig von Fenster und Schwellen; ein Stoß, dessen berechnete Steigungsabweichung die Alarmschwelle nicht erreicht, wird nicht als Alarm behandelt.
* Der Abbildungsfehler vergleicht Ausgang und ungestörte Referenz über die letzten zehn Sekunden. Angezeigt werden der mittlere absolute Fehler und sein Verhältnis zur mittleren absoluten Referenzamplitude in Prozent. Stimmen Ausgang und Referenz überein, sind beide Werte null. Bei ausschließlich nullwertiger Referenz und abweichendem Ausgang ist der Prozentwert nicht definiert.

## 6. GUI und Bedienung

* Vier zeitlich synchronisierte Diagramme zeigen Eingang und Referenz, den resultierenden Ausgang im Vergleich zum Eingang, die Steigungsabweichung und den Trackerstatus. Die LED zeigt Grün oder Rot.
* Eine Anzeige zeigt den absoluten und relativen Abbildungsfehler; sie wird mit der Darstellung aktualisiert und beim Zurücksetzen geleert.
* Das sichtbare Zeitfenster ist einstellbar; der Verlaufspuffer umfasst zehn Sekunden. Die Darstellung kann sichtbare Daten zur Entlastung zusammenfassen und soll Spitzen erhalten.
* Die Anwendung startet pausiert und bietet Start/Pause, Einzelschritt und Zurücksetzen. Beim Einzelschritt wird genau ein Sample verarbeitet. Beim Zurücksetzen bleiben Einstellungen und Betriebszustand erhalten.
* Während der Simulation und während der Pause müssen Einstellungen bedienbar bleiben. Start/Pause und die Modulationsauswahl sollen direkt erreichbar sein; Änderungen wirken auf neu erzeugte Samples.
* Die Diagrammaktualisierung soll sich bei hoher Last reduzieren, damit die GUI-Ereignisverarbeitung bedienbar bleibt. Die Sample-Erzeugung ist von der Bildrate unabhängig. Nach längeren Unterbrechungen werden je Timer-Aufruf höchstens 0,25 Sekunden Simulationszeit nachgeholt.
* Eine Prüfung der Auslagerung von Generator und Tracker in einen Worker-Thread ergab für die aktuelle Anwendung keine Verbesserung der Framezeit. Qt-Widgets werden im GUI-Thread aktualisiert; Parallelisierung kann bei künftig höherer Rechenlast erneut geprüft werden.

## 7. Dokumentation und Tests

* `documentation.md` ist aktuell zu halten und beschreibt die Anwendung und ihre Grobarchitektur. Bei mehreren Teiltools sind deren Schnittstellen zu dokumentieren; dafür sind Mermaid-Diagramme zu nutzen.
* `README.md` enthält den Einstieg, Installation und Start, Testanweisungen, einen Screenshot der laufenden Anwendung sowie `Concept.jpg` als Konzeptdarstellung mit 50 % Breite.
* Für den Projektcode gilt die MIT-Lizenz in `LICENSE`.
* Kernlogik und GUI-Bedienung einschließlich Pause, Fortsetzen und Änderungen bei laufender Simulation sind zu überprüfen. Die Tests werden mit `python -m unittest discover -s tests -v` ausgeführt.

## 8. Codierung
Halte dich immer an clean code Regeln
