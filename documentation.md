# Signal- und Dirac-Tracker

Für den schnellen Einstieg und einen Screenshot siehe [README.md](README.md).

Lokale Desktop-Anwendung zur Simulation eines driftenden Sinussignals mit Rauschen und zufälligen Dirac-Stößen. Vier zeitlich synchronisierte Diagramme zeigen Signal und Referenz, die resultierende Kurve im Vergleich zum Eingang, die Abweichung der Steigung sowie den Alarmstatus. Eine LED zeigt Grün für stabil und Rot für Alarm.

## Start

Python 3.10 oder neuer ist erforderlich. Die Abhängigkeit `PySide6-Essentials` enthält die benötigten PySide6-Qt-Module. Im Projektverzeichnis:

```shell
python -m pip install -r requirements.txt
python main.py
```

Die Abhängigkeiten werden lokal über `requirements.txt` installiert. Die `.gitignore` schließt unter anderem virtuelle Umgebungen, Python-Bytecode, lokale Editor-Einstellungen und Schlüsseldateien aus der Versionsverwaltung aus.

Die Anwendung startet pausiert. **Start/Pause** schaltet den kontinuierlichen Betrieb um; **Einzelschritt** erzeugt im pausierten Zustand genau ein Sample. Während der Pause bleiben die Bedienelemente aktiv und der Simulationstimer wird angehalten. Start/Pause, Einzelschritt, Zurücksetzen und die Auswahl der additiven Modulation befinden sich dauerhaft oben im Bedienbereich; die übrigen Einstellungen sind darunter scrollbar. **Zurücksetzen** löscht den Verlauf und setzt Generator und Tracker zurück; die eingestellten Parameter und der Betriebszustand bleiben erhalten. Änderungen an den Parametern wirken unmittelbar auf neu erzeugte Samples. Der Puffer enthält die letzten zehn Sekunden; das sichtbare Zeitfenster ist von 0,5 bis 10 Sekunden einstellbar.

## Modell und Bedienung

- Die Abtastrate beträgt 500 Samples/s. Frequenz und Amplitude des Sinus, die Stärke der Frequenzdrift und die Standardabweichung des normalverteilten Rauschens sind einstellbar. Die Frequenzdrift ist sinusförmig mit einer Periode von 20 Sekunden; negative Momentanfrequenzen werden auf null begrenzt.
- Unter **Additive Modulation** stehen Sinus, Dreieck, steigender und fallender Sägezahn, Rechteck, Puls und Trapez mit eigener Amplitude und Frequenz zur Auswahl; **Keine** deaktiviert die Addition. Das Rechteck wechselt zwischen positiver und negativer Amplitude, der Puls zwischen positiver Amplitude und null. Für beide ist der **Tastgrad** als Anteil der Periode auf dem hohen Pegel zwischen 1 und 99 % einstellbar; bei den übrigen Formen ist das Feld deaktiviert. Das Trapez entsteht aus einem Dreieck mit abgeflachten Spitzen. Die Modulationsphase beginnt bei null und läuft auch bei deaktivierter Modulation weiter; Frequenzänderungen wirken ohne Phasensprung. Rauschen und Dirac-Stöße werden anschließend addiert.
- Dirac-Stöße werden als einzelne Samples mit einstellbarer Amplitude modelliert. Ihre Ereignisse folgen einem Poisson-Prozess; die Häufigkeit ist die mittlere Anzahl pro Sekunde, keine feste Periodendauer. Eine einstellbare Verzögerung verschiebt jeden ausgelösten Stoß um die nächste auf ein Sample gerundete Dauer. Bereits ausgelöste Stöße behalten ihre ursprüngliche Amplitude und Verzögerung. Gleichzeitige Stöße werden addiert.
- Die **Referenz** ist das erzeugte Signal ohne Dirac-Stöße, einschließlich Modulation und desselben Rauschens. Sie ist im Simulator bekannt und wird dem Tracker zusammen mit dem gestörten Signal übergeben. Dies ist ein referenzbasierter Detektor; bei einer späteren echten Messquelle müsste die Referenz separat bereitgestellt oder geschätzt werden.
- Der Tracker berechnet über das einstellbare Zeitfenster die Steigung der Differenz `Signal − Referenz`. Überschreitet deren Betrag die Alarmschwelle oder erreicht sie diese, wird die LED rot. Die Steigung wird zu Beginn mit den bis dahin verfügbaren Samples berechnet.
- Bei Alarm muss sowohl die absolute Signalabweichung als auch die absolute Steigungsabweichung innerhalb der jeweiligen Recovery-Grenzen liegen. Bleiben beide Bedingungen ununterbrochen für die eingestellte Recovery-Dauer erfüllt, wird die LED grün. Eine erneute Grenzwertüberschreitung setzt die Wartezeit zurück. Bei Recovery-Dauer null erfolgt die Rücksetzung beim ersten stabilen Sample.
- Die resultierende Kurve übernimmt bei Grün den Eingangswert. Ab dem Sample, das den Alarm auslöst, hält sie den letzten bei Grün akzeptierten Wert während der gesamten Alarm- und Recovery-Phase. Beim ersten grünen Sample übernimmt sie wieder den aktuellen Eingang. Die Referenz wird nicht als Ersatzwert verwendet. Das erste Sample wird mangels vorheriger Messung übernommen; seine Steigung kann noch nicht bestimmt werden.
- Der **Abbildungsfehler** vergleicht für jedes Sample den resultierenden Ausgang mit der ungestörten Referenz. Angezeigt wird der mittlere absolute Fehler `Mittelwert(|Ausgang − Referenz|)` über die letzten zehn Sekunden sowie dieser Fehler geteilt durch `Mittelwert(|Referenz|)` in Prozent. Zu Beginn werden alle verfügbaren Samples verwendet; vor dem ersten Sample steht `–`. Bei vollständiger Übereinstimmung sind beide Werte null. Ist die Referenz im gesamten Fenster null und der Fehler ungleich null, ist der Prozentwert nicht definiert und wird als `–` angezeigt. Der Prozentwert kann über 100 % liegen. Das Zeitfenster ist unabhängig vom sichtbaren Diagrammfenster und wird beim Zurücksetzen geleert.
- Eine höhere mittlere Dirac-Häufigkeit führt typischerweise zu mehr Abweichungen; der konkrete Fehler hängt aber unter anderem von den zufälligen Stoßzeitpunkten, Signalverlauf, Schwellen und Recovery-Zeit ab und steigt nicht zwingend bei jeder Messung monoton.
- Je nach Amplitude, Fenster und Alarmschwelle kann ein Stoß unterhalb der Erkennungsschwelle bleiben. Die gestrichelten Linien im Steigungsdiagramm zeigen die positiven und negativen Alarmschwellen.

Die Sample-Erzeugung wird über einen Qt-Timer gesteuert. Für die Diagramme werden bis zu etwa 60 Aktualisierungen pro Sekunde angestrebt; bei hoher Zeichenlast wird die Bildrate automatisch reduziert, damit die Oberfläche bedienbar bleibt. Die Darstellung begrenzt die sichtbaren Daten und fasst bei Bedarf Werte unter Erhalt ihrer Spitzen zusammen; die Verarbeitung der Samples bleibt davon unabhängig. Die Samples werden anhand der verstrichenen Zeit erzeugt. Nach einer Unterbrechung des GUI-Threads werden pro Timer-Aufruf höchstens 0,25 Sekunden nachgeholt; die simulierte Zeit kann dadurch gegenüber der Echtzeit zurückbleiben.

Die adaptive Bildrate orientiert sich an den beobachteten Timer-Verzögerungen. Bei gleichbleibender Last stabilisiert sich das Aktualisierungsintervall; sinkt die Last, nähert es sich wieder dem Zielwert. Ein experimenteller Test mit PyQtGraph-OpenGL war auf dem getesteten Windows-System langsamer als die Qt-Standarddarstellung und ist daher nicht standardmäßig aktiviert.

### Performance und Parallelisierung

Eine beispielhafte Messung unter Windows mit 5.000 Samples und vier sichtbaren Diagrammen ergab rund 42 ms pro vollständiger Diagrammaktualisierung einschließlich Qt-Ereignisverarbeitung. Die Erzeugung und Auswertung von 500 Samples – einer Sekunde Simulation – benötigte dagegen rund 3 bis 5 ms. Die Werte hängen von Hardware, Fenstergröße und Systemlast ab.

Ein Vergleich mit acht Samples pro Frame zeigte durch die Auslagerung von Generator und Tracker in einen Worker-Thread keine Verbesserung der Framezeit. Die Darstellung bleibt der größte Kostenpunkt und muss bei Qt-Widgets im GUI-Thread erfolgen. Deshalb läuft die Verarbeitung derzeit ohne zusätzlichen Worker; bei wesentlich aufwendigerer Signalanalyse oder höheren Abtastraten sollte die Auslagerung erneut geprüft werden.

## Grobarchitektur und Schnittstellen

```mermaid
flowchart LR
    Main[main.py: Qt Event-Loop] --> Window[MainWindow: Timer und Bedienelemente]
    Window -->|Konfiguration und next_sample| Generator[SignalGenerator]
    Generator -->|SignalSample: Zeit, Referenz, Signal, Stoß| Window
    Window -->|update mit SignalSample| Tracker[SlopeTracker]
    Tracker -->|TrackerResult: Steigungsabweichung, Signalabweichung, Alarm, Ausgang| Window
    Window -->|Referenz und Ausgang| ErrorTracker[ErrorTracker: Abbildungsfehler]
    ErrorTracker -->|Mittelwert und Prozent| Window
    Window -->|Samples und Ergebnisse| Plots[PlotsWidget: vier Diagramme]
    Window -->|Alarmstatus| LED[LedWidget]
```

`core/` enthält die von Qt unabhängigen Klassen. `SignalConfig` und `TrackerConfig` halten die Parameter; `SignalGenerator.next_sample()` liefert ein `SignalSample`, `SlopeTracker.update(sample)` ein `TrackerResult`. `ErrorTracker.update(reference, output)` sammelt die Messwerte und `result()` liefert den gleitenden Abbildungsfehler. Mit einem festen Seed ist die Signalerzeugung reproduzierbar. `gui/` enthält Darstellung und Steuerung; `main.py` startet die Anwendung.

```mermaid
stateDiagram-v2
    [*] --> Grün
    Grün --> Rot: Betrag der Steigungsabweichung >= Alarmschwelle
    Rot --> Rot: Abweichung zu groß oder Recovery-Zeit noch nicht erreicht
    Rot --> Grün: Signal und Steigung während Recovery-Zeit stabil
```

## Tests

```shell
python -m unittest discover -s tests -v
```
