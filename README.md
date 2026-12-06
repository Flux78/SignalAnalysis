# Signal- und Dirac-Tracker

Eine lokale Python-Desktop-Anwendung zur Simulation und Echtzeit-Auswertung eines driftenden Sinussignals mit Rauschen und zufälligen Dirac-Stößen.

## Screenshot

![Laufende Simulation mit Signal, Ausgang, Steigungsabweichung und Trackerstatus](Screenshot.png)

## Konzept

Die Konzeptdarstellung zeigt das Eingangssignal mit Dirac-Stößen, den gefilterten Sample-and-Hold-Ausgang und die Statusanzeige:

<img src="Concept.jpg" alt="Konzept: Eingangssignal, Sample-and-Hold-Ausgang und Statusanzeige" width="50%">

## Funktionen

- Konfigurierbare Signalparameter sowie Häufigkeit, Amplitude und Verzögerung der Dirac-Stöße
- Additive Sinus-, Dreieck-, Sägezahn-, Rechteck-, Puls- und Trapezmodulation mit einstellbarer Amplitude und Frequenz; Tastgrad für Rechteck und Puls
- Vier synchronisierte Diagramme für Signal und Referenz, resultierende Kurve, Steigungsabweichung und Trackerstatus
- Referenzbasierte Erkennung mit einstellbarer Alarmschwelle und Recovery-Zeit; Statusanzeige über eine Grün/Rot-LED
- Bei Alarm wird der letzte akzeptierte Eingangswert bis zur Erholung am Ausgang gehalten
- Abbildungsfehler zwischen Ausgang und Referenz als Mittelwert und Prozentwert über die letzten zehn Sekunden
- Kontinuierlicher Betrieb, Pause, Einzelschritt und Zurücksetzen

Der Tracker vergleicht das gestörte Signal mit dem im Simulator bekannten ungestörten Referenzsignal. Dieses enthält dasselbe Rauschen wie das Messsignal.

## Voraussetzungen

- Python 3.10 oder neuer
- PySide6-Essentials, pyqtgraph und NumPy (siehe `requirements.txt`)

## Installation und Start

Im Projektverzeichnis:

```shell
python -m pip install -r requirements.txt
python main.py
```

Die Anwendung startet pausiert. Mit **Start** beginnt die Simulation; die Parameter können während des Betriebs angepasst werden.

## Tests

```shell
python -m unittest discover -s tests -v
```

## Dokumentation

Weitere Informationen zu Bedienung, Signalmodell, Tracker und Architektur stehen in [documentation.md](documentation.md). Die Projektanforderungen sind in [SPEC.md](SPEC.md) beschrieben.

## Lizenz

Der Projektcode steht unter der [MIT-Lizenz](LICENSE). Das Konzeptbild `Concept.jpg` stammt vom Projektautor.
