<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="../documentation_images/maptasker_logo_dark.png">
    <img src="../documentation_images/maptasker_logo_light.png" alt="MapTasker">
  </picture>
</p>

<div align="center">

![PyPI](https://img.shields.io/pypi/v/maptasker)
![PyPI - Downloads](https://img.shields.io/pypi/dm/maptasker?color=green&label=downloads)
![Downloads](https://static.pepy.tech/personalized-badge/maptasker?period=total&units=international_system&left_color=grey&right_color=green&left_text=downloads)
![Python](https://img.shields.io/python/required-version-toml?tomlFilePath=https%3A%2F%2Fraw.githubusercontent.com%2Fmctinker%2FMap-Tasker%2Frefs%2Fheads%2FMaster%2Fpyproject.toml)
![PyPI - Lizenz](https://img.shields.io/pypi/l/maptasker)
![](https://tokei.rs/b1/github/mctinker/Map-Tasker)
[![Sourcery](https://img.shields.io/badge/Sourcery-enabled-brightgreen)](https://sourcery.ai)
[![Code Style: ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)
[![pytest](https://img.shields.io/badge/tested%20with-pytest-blue?logo=pytest)](https://docs.pytest.org/)
[!["Buy Me A Coffee"](../documentation_images/coffee.png)](https://www.buymeacoffee.com/mctinker)

</div>

<p align="center">
  <b>Read this in:</b>
  <a href="../README.md">English</a> •
  <a href="README.zh-CN.md">简体中文</a> •
  <a href="README.es.md">Español</a> •
  <a href="README.hi.md">हिन्दी</a> •
  <a href="README.fr.md">Français</a> •
  <a href="README.ar.md">العربية</a> •
  <a href="README.de.md">Deutsch</a> •
  <a href="README.da.md">Dansk</a> •
  <a href="README.fi.md">Suomi</a> •
  <a href="README.ru.md">Русский</a> •
  <a href="README.ko.md">한국어</a> •
  <a href="README.ja.md">日本語</a>
</p>

---

# MapTasker

> Diese Übersetzung wurde automatisch erstellt. Bei Abweichungen gilt die [ursprüngliche englische README](../README.md).

Zeigen, bearbeiten und analysieren Sie Ihre Tasker-Projekte, -Profile, -Aufgaben und -Szenen in Ihrem Desktop-Browser (macOS, Windows 11 oder Linux) mithilfe der Tasker-Sicherung oder der exportierten XML-Datei.

Konfigurationskarte (Configuration Map)...
![MapTasker-Konfigurationskarte: ein Project, seine Profiles und seine Tasks als farblich codierte, eingerückte Gliederung, mit den nummerierten Actions jeder Task und ihren Einstellungen darunter](../documentation_images/intro.png)

Diagrammkarte (Diagram Map)...
![MapTasker-Diagrammkarte: ein Project und seine Profiles als Kästen gezeichnet mit ihren Tasks darunter, und Linien, die zeigen, welche Task welche andere Task aufruft, mit einem hervorgehobenen Aufrufpfad](../documentation_images/Introd.png)

[[Weitere Beispiele]](<https://github.com/mctinker/Map-Tasker/wiki#sample-output>)

Dies ist eine Anwendung, die [Tasker](https://tasker.joaoapps.com/) ergänzt und für die Ausführung in einem Webbrowser gedacht ist (siehe [Hinweis 1](#1)).

Ich stellte fest, dass meine Tasker-Projects/-Profiles/-Tasks/-Scenes immer unübersichtlicher wurden und mein Telefon zu klein war, um bequem durch sie zu navigieren. Deshalb habe ich ein Python-Programm geschrieben, das anhand der Tasker-Backup-XML-Datei, die ich auf meinem Desktop-Laufwerk gespeichert hatte, eine vollständige Karte meiner gesamten Konfiguration in meinem Webbrowser erstellt.

Mit der Zeit habe ich die Karte um viele zusätzliche Optionen erweitert, darunter die Möglichkeit, Tasker-Objekte zu bearbeiten und eine eingehende Analyse der Tasker-Konfiguration zu erhalten.

Das Tasker-Backup oder eine andere von Tasker exportierte XML-Datei kann entweder manuell auf Ihr PC-/Mac-/Linux-/Cloud-Laufwerk hochgeladen werden, oder dieses Programm kann sie direkt von Ihrem Android-Gerät abrufen (siehe [Hinweis 2](#2)).

## Funktionen

### Ihre Konfiguration anzeigen

- Wählen Sie hier das gewünschte Detaillierungsgrad für die Ausgabe, von einer zusammenfassenden Übersicht bis hin zu einer sehr detaillierten Darstellung Ihrer Konfiguration.
- Zeige nur ein einzelnes Projekt, Profil, eine einzelne Aufgabe oder Szene an … oder die gesamte XML-Konfiguration.
- Profile und Aufgabenbedingungen ein-/ausschließen: Zustände, Ereignisse usw.
- Entweder alles einfach ausgeben oder die Ausgabe durch Ausrichtung aller Felder optisch ansprechender gestalten.
- Zeigen Sie ein Diagramm Ihrer gesamten Tasker-Konfiguration sowie einen Aufgabenfluss an.
- Ändern Sie das Aussehen: Wählen Sie den Modus „hell“ oder „dunkel“, Ihre bevorzugte Schriftart und die Farben der verschiedenen Elemente der Ausgabe.
- Projekt-, Profil- und Aufgabenbezeichnungen durch Kursiv-, Fettdruck-, Hervorhebungs- und/oder Unterstreichungsformatierung hervorheben.
- TaskerNet-Beschreibungen und/oder Tasker-Einstellungen einbeziehen.
- Für komplexe Konfigurationen können Sie optional ein Wörterbuch mit Verknüpfungen zu Ihren Projekten, Profilen, Aufgaben und Szenen hinzufügen.
- Erweiterte Suche und strukturierte Funktion „Suchen und Ersetzen“.
- Fügen Sie Ihren Projekten, Profilen, Aufgaben und Szenen Notizen und Tags hinzu.
- Definieren Sie, „was wann ausgelöst wird“, basierend auf einer bestimmten Bedingung (Status oder Ereignis).

### Bearbeiten und ändern

- Projekte, Profile, Aufgaben und Szenen hinzufügen und bearbeiten.
- Ein Tasker-Objekt aus einer anderen XML-Datei importieren, einschließlich aller zugehörigen Abhängigkeiten.
- Konvertieren Sie eine ältere Szene in einen Entwurf für das neue Szenenformat (Scenes V2).
- Globale Variablen verwalten: Anzeigen, wo jede Variable definiert und verwendet wird, eine Variable überall umbenennen, ihren Wert ändern und sie an Ihr Telefon senden.
- Alle angezeigten Texte (Flash, Benachrichtigungen, Sprachausgabe, Dialoge, Szenenbeschriftungen) werden als Tabelle extrahiert, um sie zu übersetzen oder zu bearbeiten. Die bearbeiteten Texte werden anschließend wieder eingefügt.
- Benennungs- und Strukturregeln anwenden und ein großes Projekt in kleinere Projekte aufteilen.
- Projekt-Abhängigkeiten: Hier sehen Sie, welche Projekte Aufgaben, Szenen und globale Variablen verwenden, die in anderen Projekten definiert sind, und welche nur gemeinsam aufgeteilt werden können.

### Analysieren und überprüfen

- Analysieren Sie die Integrität der Tasker-XML-Datei sowie die zahlreichen Variablen in der gesamten Konfiguration.
- Aufgaben identifizieren, die zu viele „Aktionen“ enthalten und möglicherweise in mehrere Aufgaben aufgeteilt werden sollten, und Aufgaben finden, die nahezu identisch sind.
- Kompatibilitätsprüfung: Hier sehen Sie, welche der in Ihrer Konfiguration verwendeten Aktionen, Ereignisse und Zustände in einer neueren Tasker-Version eingeführt wurden, und wo diese jeweils verwendet werden.
- Fehlende Ressourcen: Finden Sie die Dateien, Ordner, Bilder, Audiodateien, Szenen und Apps, auf die sich Ihre Tasks beziehen, die aber nicht auf Ihrem Telefon vorhanden sind.
- Erstellen Sie eine Liste aller Elemente, die ein Task außerhalb des Android-Geräts verwendet, und aller Elemente, die von außerhalb eingehen.
- Plugin-Ausmusterungs-Assistent: Finden Sie die Plugins, die Sie verwenden, und erfahren Sie, welche Funktionen Tasker jetzt selbst bietet, welche integrierten Funktionen diese ersetzen und wo das Plugin verwendet wird.
- Checkliste für neues Smartphone: Hier finden Sie alles, was auf Ihrem neuen Smartphone installiert, aktiviert, eingegeben und freigegeben werden muss. Die Liste wird mit den Einstellungen Ihres bereits eingerichteten Smartphones verglichen, und Ihr Fortschritt wird gespeichert.
- Option „KI-Analyse“, um ein bestimmtes Projekt, Profil, eine bestimmte Aufgabe oder Szene mithilfe der serverbasierten Modelle ChatGPT/Claude/Gemini oder der lokal verfügbaren Modelle Llama (über Ollama) zu analysieren.
- Vergleichen Sie eine XML-Datei mit der geladenen XML-Datei, listen Sie Änderungen seit einem bestimmten Datum auf und führen Sie eine Trendanalyse durch, um zu sehen, ob sich Ihr Code verbessert (oder nicht).
- Die Logik einer Aufgabe Schritt für Schritt durchgehen und einen Durchlauf mit einem anderen vergleichen.
- Ermitteln Sie, was Ihren Akku stark beansprucht.

### Mit Ihrem Android-Gerät arbeiten

- Verwenden Sie die exportierte XML-Datei oder rufen Sie die XML-Datei direkt von Ihrem Android-Gerät ab, um die Konfiguration abzugleichen.
- Projekte, Profile, Aufgaben und Szenen zurück an Tasker auf Ihrem Android-Gerät senden.
- Führen Sie eine Echtzeitüberwachung auf dem Android-Gerät aus, um zu sehen, welche Profile und Aufgaben aktiviert werden.
- Überprüfen Sie TaskerNet auf Aktualisierungen für Projekte, Profile und Aufgaben und wenden Sie diese gegebenenfalls an.
- Verwenden Sie Tasker 6.8.1 Beta oder eine neuere Version, um diesen Computer mit Ihrem Smartphone zu verbinden, damit Sie Tasker über das LAN (MCP) steuern und dessen Funktionen über eine Konsole ausführen können, die vor jeder Änderung an Ihrem Smartphone um Bestätigung bittet.

### Machen Sie es, wie Sie möchten.

- Befehlszeilen- oder grafische Benutzeroberfläche. Die Funktionen „Integritätsprüfung“, „Vergleich“, „Änderungen seit“, „Trend“ und „Export“ können auch ohne Fenster ausgeführt werden, um eine tägliche Überprüfung durchzuführen (siehe [Berichte über die Befehlszeile](#reports-from-the-command-line)).
- Einstellungen für die Laufzeit speichern und wiederherstellen.
- Automatische Erkennung neuer Versionen und optionale Installation.
- „Diagnosedaten kopieren“ (unter „Problem melden“) kopiert die Versions-, System- und aktuellen Problemangaben in Ihre Zwischenablage, wobei Pfade, Namen und Schlüssel entfernt werden, damit eine Fehlerbeschreibung alle notwendigen Informationen zur Ursachenfindung enthält.

## Programmabhängigkeiten

### - Python Version 3.11 oder höher

### - Vollständige oder teilweise Tasker-XML-Datei: backup.xml oder eine andere von Tasker exportierte XML-Datei

&nbsp;&nbsp;&nbsp;Sie werden aufgefordert, Ihre von Tasker exportierte XML-Datei (z. B. backup.xml) auf Ihrem Desktop zu suchen und auszuwählen, erstellt von Tasker Version 5 oder Version 6. Optional können Sie sie auch direkt von Ihrem Android-Gerät abrufen (siehe [Hinweis 2](#2)).

### - KI-Analyse

&nbsp;&nbsp;&nbsp;Dies erfordert einen gültigen API-Schlüssel bei Verwendung der serverbasierten Analyse und/oder die Installation von Ollama für die lokale Analyse (siehe [Hinweis 3](#3)).

## Installation

Dieses Programm und alle seine Voraussetzungen benötigen etwa 230 MB Speicherplatz. Es wird empfohlen, es in einer virtuellen Umgebung zu installieren (Option 2).

| | pip| uv |
|---|---|---|
| Installieren| `python -m pip install maptasker -U` | `uv add maptasker` |
| Mit KI-Analyse installieren| `python -m pip install "maptasker[ai]" -U` | `uv add "maptasker[ai]"` |
| Ausführen| `maptasker` | `uv run maptasker` |

Die KI-Analysefunktionen benötigen zusätzliche Bibliotheken (OpenAI, Anthropic, Google und Ollama). MapTasker installiert diese nicht automatisch. Wenn Sie diese Funktionen nutzen möchten, installieren Sie MapTasker mit dem Zusatz „`ai`“, wie in der zweiten Zeile angegeben.

### Installation in einer virtuellen Umgebung

`xxx` ist ein Verzeichnis, in dem Sie die virtuelle Umgebung einrichten möchten.

2- Um es in einer virtuellen Umgebung zu installieren, geben Sie den folgenden Befehl in Terminal/Eingabeaufforderung ein:

```
cd xxx
python -m venv venv
source venv/bin/activate          # macOS/Linux
venv\Scripts\activate             # Windows
pip install maptasker
```

  ...oder...

```
cd xxx
uv venv
source .venv/bin/activate         # macOS/Linux
.venv\Scripts\activate            # Windows
uv pip install maptasker
```

## Verwendung

### Schnellstart

1. Führe `maptasker` (oder `uv run maptasker`) aus. Ein Browser-Tab öffnet sich im MapTasker-Fenster unter `http://127.0.0.1:8080` oder am nächsten freien Port, falls Port 8080 bereits belegt ist.
2. Laden Sie eine Konfiguration unter **Ausführung** im Bedienfeld auf der rechten Seite.
   - **Lokale XML-Datei auswählen**: Wählen Sie eine Tasker-Backup- oder exportierte XML-Datei auf diesem Computer aus.
   - **Demo-Konfiguration laden**: Eine Beispiel-Sicherung, mit der Sie sich ein Bild machen können, falls Sie keine eigene zur Hand haben.
   - **XML von Android-Gerät abrufen**: Ruft die Datei von Ihrem Smartphone ab (siehe [Hinweis 2](#2)).
3. Klicken Sie unter „Anzeigeeinstellungen“ auf „**Karte**“, „**Diagramm**“ oder „**Baumansicht**“. Die Optionen auf der linken Seite (Detailgrad, Bedingungen, Namen, Schriftart) bestimmen, was angezeigt wird.
4. Geben Sie oben im rechten Bereich **Befehl suchen…** ein, um die anderen Tools wie z. B. Health Check, Compatibility Check oder Missing Resources zu finden.

### Berichte über die Kommandozeile<a id="reports-from-the-command-line"></a>

Health Check, Compare, Changes Since, Export und eine Ordnerüberwachung (watch) laufen ohne Fenster, sodass ein nächtliches Tasker-Backup automatisch überprüft werden kann (über `cron`, die Aufgabenplanung, `launchd` oder einen CI-Job):

```
maptasker -healthcheck -file backup.xml                 # problems in a backup
maptasker -compare older.xml newer.xml                  # what differs between two backups
maptasker -changes_since week -file backup.xml          # what changed: today, week, month, all, a date, or 3d
maptasker -trend -file backup.xml                       # is the configuration getting healthier or messier
maptasker -export map -format md -file backup.xml       # the Map (or diagram) as md, json or pdf
maptasker -text export -file backup.xml                 # every piece of text a person reads, as a table to translate or edit
maptasker -text apply -table edited.csv -file backup.xml  # put the edited table back
maptasker -watch ~/TaskerBackups                        # record each new backup in the history
```

- **`-file`** erstellt eine Sicherungskopie oder verwendet einen Ordner (die neueste `.xml`-Datei darin wird verwendet). **`-outdir`** legt fest, wo die Dateien gespeichert werden, und **`-save`** speichert den Bericht ebenfalls als Datei, so wie es das Fenster tut.
- **Nur der Bericht wird an die Standardausgabe ausgegeben**; alles andere wird an die Standardfehlerausgabe geleitet, sodass `maptasker -healthcheck -file backup.xml > report.txt` einen übersichtlichen Bericht liefert.

- **Der Verlauf.** Eine geladene Sicherungskopie wird im Konfigurationsverlauf gespeichert, den `-changes_since` ausliest.
  - `-watch FOLDER` protokolliert jedes neue, vollständige Backup, das in `FOLDER` erscheint, und ordnet es dem Datum der Datei zu, sodass die Historie auch an Tagen gefüllt wird, an denen Sie MapTasker nicht geöffnet haben.
  - `-watch FOLDER -once` wird einmalig für eine geplante Aufgabe ausgeführt.
  - Der Verlauf wird in einem Ordner namens `MapTasker_Timeline` im Verzeichnis gespeichert, von dem aus MapTasker ausgeführt wird. Daher sollte ein geplanter Job `-history_dir` verwenden, um auf denselben Ordner zu verweisen, den auch das Fenster verwendet.

- **Nichts anderes wird geändert.** Diese Ausführungen öffnen niemals einen Browser und überschreiben niemals die Einstellungen, die das Fenster speichert.

- **Rückgabewerte** ermöglichen es einem Skript, auf das Ergebnis zu reagieren:

  | Code | Bedeutung |
  |---|---|
  | 0 | Fertig, und es gab nichts zu melden |
  | 10 | Der Bericht hat etwas gefunden: Health-Check-Fehler (`-fail_on warning`, um Warnungen einzuschließen, `-fail_on never`, um sie zu ignorieren), oder Unterschiede |
  | 11 | `-changes_since` hatte keine frühere Konfiguration zum Vergleich (der erste Lauf beginnt den Verlauf) |
  | 1 | Programmfehler |
  | 2 | Eine Datei konnte nicht geschrieben werden (einschließlich eines `-outdir`-Ordners, der nicht verwendet werden kann), oder die Ausgabe konnte nicht erstellt werden |
  | 3 | Die Datei ist kein gültiges Tasker-Backup |
  | 5 | Das angeforderte einzelne Project, Profile oder Task (`-project`, `-profile` oder `-task`) wurde nicht gefunden |
  | 6 | Es wurde keine Datei angegeben, oder die Datei bzw. der Ordner existiert nicht |
  | 7 | Ungültige Option, z. B. eine falsche Farbe, ein unbekannter `-fail_on`-Wert, oder der Vergleich einer Datei mit sich selbst |
  | 8 | Die Anfrage an das Android-Gerät, auf dem der Tasker-Server läuft, ist fehlgeschlagen |

## Programmausgabe

MapTasker erzeugt mehrere Ausgabedateien, sowohl auf dem Desktop als auch auf dem Android-Gerät.

Eine vollständige Liste der von MapTasker erzeugten Ausgabe finden Sie im [Wiki](https://github.com/mctinker/Map-Tasker/wiki/Generated-Output).

## Mehr: [[Runtime-Optionen]](https://github.com/mctinker/Map-Tasker/wiki/Runtime-Options)&nbsp;&nbsp;&nbsp;[[Beispielausgabe]](https://github.com/mctinker/Map-Tasker/wiki#sample-output)

## Projektstruktur

Ein kurzer Überblick über die wichtigsten Dateien und ihren Zweck:

- `maptasker/`: Enthält den Hauptanwendungscode.
  - `maptasker/src/`: Die Haupt-Python-Quelldateien für die Logik von MapTasker, in Unterpaketen nach Schicht organisiert.
    (eine Schicht kann nur die darunter liegenden importieren; `lint-imports` erzwingt dies):
    - `gui/`: Die NiceGUI-Fenster, Dialoge und ihre Ereignisbehandler.
    - `device/`: Was die App MapTasker auf dem Android-Gerät über den HTTP-Server von Tasker tut.
    - `mapops/`: umfassende Ersetzung, Neugestaltung, Reparatur, Wiederherstellung und Entwurf; sowie die Werkzeuge für TaskerNet und die Überprüfung der Einsatzbereitschaft.
    - `analysis/`: Frage, die nur zur Lesezugriff bestimmt ist und sich auf eine Konfiguration bezieht.
    - `mapgen/` und `edit/`: Wiederherstellung aus einer Sicherung und Erstellung der Karte, sowie der Task-, Profil-, Projekt- und Szene-Editoren.
    - `core/`: Zustand, Tasker-Aktionstabellen und gemeinsame Hilfsprogramme.
    - `mapit.py`, `progargs.py`, `runcli.py`, `rungui.py`, `clireports.py`: die Eintrittspunkte.
  - `maptasker/assets/`: Statische Assets wie Icons, Bilder und JSON-Daten, die von der Anwendung verwendet werden.
  - `maptasker/locale`: Sprachdateien für Übersetzungen.
- `documentation_images/`: Bilder, die in dieser README-Datei und anderen Dokumentationen verwendet werden.
- `tools/`: Werkzeuge, die während der Entwicklung verwendet wurden.
- `tests/`: Enthält Testskripte und zugehörige Dateien, die zur Sicherstellung der Codequalität verwendet werden.
- `maptasker/main.py`: Der Einstiegspunkt hinter dem Befehl `maptasker`. Verwenden Sie `python -m maptasker.main`, nachdem Sie ein Repository kloniert haben.
- `LICENSE`: Die Lizenzdatei für das Projekt (MIT-Lizenz).
- `README.md`: Diese Datei.
- `Changelog.md`: Ein Protokoll aller Änderungen, die in jeder Version vorgenommen wurden.
- `pyproject.toml`: Projektmetadaten und Konfiguration des Build-Systems.

## Lizenz

Dieses Projekt ist unter der [MIT-Lizenz](../LICENSE) lizenziert.

Die MIT-Lizenz ist eine freizügige Open-Source-Lizenz, die am Massachusetts Institute of Technology (MIT) entstanden ist. Als freizügige Lizenz schränkt sie die Weiterverwendung nur sehr begrenzt ein und weist daher eine hohe Lizenzkompatibilität auf.

Kurz gesagt bedeutet dies, dass Sie Folgendes frei tun dürfen:

- **Verwenden**: Die Software für jeden Zweck (kommerziell oder privat) verwenden.
- **Ändern**: Die Software modifizieren.
- **Verteilen**: Die Original- oder modifizierte Software verteilen.
- **Unterlizenzieren**: Die Software unterlizenzieren.

Sie müssen:

- **Copyright einbeziehen**: Den ursprünglichen Copyright-Hinweis und die Lizenz selbst in jedem wesentlichen Teil der Software einbeziehen.

Die Software wird "WIE SIE IST" ohne jegliche Garantie bereitgestellt. Den vollständigen Lizenztext finden Sie in der Datei [LICENSE](../LICENSE).

## Fehlerbehebung und FAQ

**F: Das `MapTasker_Map.txt`-Diagramm sieht im Windows-Editor (Notepad) falsch ausgerichtet aus.**

A: Der Editor verarbeitet möglicherweise die Abstände dieser Datei nicht korrekt.

Es wird empfohlen, einen anderen Texteditor wie Notepad++, VS Code oder Typepad zu verwenden (und ihn als Standard für `.txt`-Dateien festzulegen). Stellen Sie sicher, dass der 'Zeilenumbruch' deaktiviert ist und eine Monospace-Schrift verwendet wird.

**F: Wie rufe ich die Tasker-XML-Datei direkt von meinem Android-Gerät ab?**

A: Voraussetzungen:

1- Browser und Android-Gerät müssen sich im gleichen lokalen Netzwerk befinden.

2- Die folgenden beiden Beispiel-Tasker-Projekte müssen auf Ihrem Ziel-Android-Gerät installiert sein, wobei alle Profile aktiviert sein müssen:

  ['Beispielprojekt „HTTP-Server“ für Tasker'](https://taskernet.com/shares/?user=AS35m8ne7oO4s%2BaDx%2FwlzjdFTfVMWstg1ay5AkpiNdrLoSXEZdFfw1IpXiyJCVLNW0yn&id=Project%3AHttp+Server+Example)
['Tasker-Projekt „Tasker HTTP API“'](https://taskernet.com/shares/?user=AS35m8l2%2FwhEId3sxz1jQWC8bgdrFTfNum%2BukXm6kwMk%2F4aLMYkmj8YbXhSTAjxapw%3D%3D&id=Project%3ATasker+HTTP+API)

Weitere Informationen finden Sie im Abschnitt [Hinweis 2](#2) dieser README-Datei.

**F: Diagramm-Verbindungen sind bei Namen in Chinesisch, Koreanisch oder Japanisch falsch ausgerichtet.**

A: Dies ist ein bekanntes Problem im Zusammenhang mit den Schrift-Metriken dieser Sprachen in der Diagramm-Bibliothek.

**F: Warum sind manche Task-Actions und Profile-States/Events nicht zum Bearbeiten/Hinzufügen verfügbar?

A: In manchen Fällen erfordern diese Actions, Events oder States Informationen, die nur auf Android und/oder innerhalb von Tasker selbst verfügbar sind. Das Zulassen einer Bearbeitung würde zu einer unvollständigen Task oder einem unvollständigen Profile führen, was einen Tasker-Fehler verursachen würde.

## Hinweise

Details zu einigen der im Abschnitt "Fehlerbehebung und FAQ" erwähnten Punkte sind hier für zusätzlichen Kontext aufgeführt.

### 1
**Besonderheiten unter Windows 11:**

- Nur Windows 11 wird unterstützt. Keine früheren Windows-Versionen werden unterstützt.
- Bei Anzeigeproblemen von `MapTasker_Map.txt` im Editor verwenden Sie einen alternativen Texteditor wie Typepad und legen Sie ihn als Standard für `.txt`-Dateien fest.

### 2
**Direktes Abrufen von XML von Android:**

Um die Tasker-XML-Datei direkt abzurufen:

- Stellen Sie sicher, dass sowohl der Computer als auch das Android-Gerät mit demselben lokalen Netzwerk verbunden sind und dass Tasker ausgeführt wird.
- Das Tasker-Projekt „['Http Server Example'](https://taskernet.com/shares/?user=AS35m8ne7oO4s%2BaDx%2FwlzjdFTfVMWstg1ay5AkpiNdrLoSXEZdFfw1IpXiyJCVLNW0yn&id=Project%3AHttp+Server+Example)“ und das Tasker-Projekt „['Tasker HTTP API'](https://taskernet.com/shares/?user=AS35m8l2%2FwhEId3sxz1jQWC8bgdrFTfNum%2BukXm6kwMk%2F4aLMYkmj8YbXhSTAjxapw%3D%3D&id=Project%3ATasker+HTTP+API)“ müssen auf dem Android-Gerät installiert und aktiv sein, und der Server muss laufen. Vergessen Sie nicht, die Aufgabe „Update GD HTTP Info“ auszuführen und (nur beim ersten Mal) Ihre Google Drive-ID einzugeben, wenn Sie dazu aufgefordert werden.
  - HINWEIS: MapTasker bietet die Möglichkeit, das Beispiel „Http Server“ für Sie zu installieren. Diese Option finden Sie im Bereich „XML VON EINEM ANDROID-GERÄT ABrufen“. Beachten Sie jedoch, dass die „Tasker HTTP API“ vorab installiert sein muss, damit dies funktioniert.
- Nach dem Abrufen wird die XML-Datei auf Ihrem Desktop gespeichert und muss nicht ständig erneut abgerufen werden, es sei denn, sie wurde geändert.
- Verschiedene andere Funktionen von MapTasker fordern Sie zunächst auf Ihrem Android-Gerät auf, die Berechtigung zur Ausführung der jeweiligen Funktion zu erteilen.

### 3
**KI-Unterstützung**

Die KI-Analyse ist nur über die grafische Oberfläche verfügbar. Sie können eine Analyse nur mit einem einzelnen Project, Profile, Task oder Scene durchführen. Unterstützt werden serverbasiertes OpenAi (ChatGPT), Gemini und Anthropic sowie lokal basierte Llama-Modelle.

Llama-basierte Modelle werden über [Ollama](https://ollama.com/) unterstützt, das Sie manuell herunterladen, installieren und einmal ausführen müssen, um den Server auf Ihrem Desktop einzurichten. MapTasker lädt die Llama-Modelle für Sie dynamisch, falls sie noch nicht geladen sind.

Die unterstützenden KI-Bibliotheken (OpenAI, Anthropic, Google und Ollama) werden nicht mit MapTasker installiert, und MapTasker installiert sie auch nicht automatisch für Sie. Wenn Sie eine KI-Analyse durchführen möchten, installieren Sie MapTasker mit dem Zusatzpaket `ai` (oder `pip install "maptasker[ai]"` bzw. `uv add "maptasker[ai]"`). Wenn Sie eine Analyse ohne die erforderliche Bibliothek ausführen, zeigt MapTasker eine Warnmeldung an, in der das fehlende Paket und der Installationsbefehl genannt werden. Wenn Sie also nicht vorhaben, KI zu verwenden, entstehen keine zusätzlichen Ressourcenkosten.

## Hinweise zur Bearbeitung und Analyse der Anwendung
**MapTasker-Hinweise zur Bearbeitung und Analyse**

Weitere Informationen finden Sie im Dokument [Einschränkungen](https://github.com/mctinker/Map-Tasker/blob/Master/caveats.md).

## To-Do-Liste (in keiner bestimmten Reihenfolge)

- [x] Live Run Monitor: live streamen, welche Profiles und Tasks auf dem Telefon ausgelöst werden, und sie in der Diagram-Ansicht hervorheben

- [ ] Persönliche Snippet-Bibliothek: wiederverwendbare Action-Sequenzen, Tasks und Profile-Vorlagen speichern und mit Parametern einfügen

- [ ] Erklärungen in einfacher Sprache in der Map: eine von KI geschriebene, zwischengespeicherte und bearbeitbare Ein-Zeilen-Zusammenfassung jedes Profile und jeder Task

- [x] Fehlende-Ressourcen-Prüfer: überprüfen, ob die Dateien, Ordner, Bilder, Töne, Scenes und Apps, auf die Ihre Actions verweisen, noch existieren

- [ ] Aufgaben-Einstellungen für Tasker speichern/festlegen

- [x] Komplexitäts- und Trend-Dashboard: Verfolgen von Task-Länge, Verschachtelung, Aufruf-Kettentiefe und Befunden im Zeitverlauf

## Datenschutzerklärung

Es werden keinerlei Informationen über das Netzwerk erfasst und an mich oder Dritte gesendet, außer den unten aufgeführten (Netzwerkverkehr).

Wenn Sie einen Fehler melden, werden Sie höchstwahrscheinlich gebeten, die Ausgabeprotokolldatei des Fehlers und Ihre XML-Datei bereitzustellen, beide werden ausschließlich zur Fehlerbehebung des Programms verwendet und danach sofort gelöscht.

Wenn Sie einen Fehler melden, werden Sie höchstwahrscheinlich aufgefordert, die Ausgabeprotokolldatei des Fehlers und Ihre XML-Datei bereitzustellen. Beide Dateien werden ausschließlich zur Fehlerbehebung des Programms verwendet und anschließend sofort gelöscht.

Der Netzwerkverkehr ist wie folgt:

- Lokaler LAN-Datenverkehr beim direkten Abrufen der XML-Datei von Ihrem Android-Gerät.
- Beim Start einmal täglich wird geprüft, ob auf pypi.org eine neue Version verfügbar ist.
- Aktualisiere das Programm von pypi.org (über `pip`), wenn im GUI die Option „Upgrade“ ausgewählt ist.
- Liest die Datei „Changelog.md“ von „<https://github.com/mctinker/Map-Tasker>“, wenn im Benutzerinterface „Neuheiten“ ausgewählt ist.
- Wenn Sie TaskerNet auf Updates prüfen, fragen Sie 'taskernet.com' nach einem freigegebenen Projekt, Profil oder einer Aufgabe. Die Anfrage enthält die Adresse der Freigabe sowie den Namen und die Version von MapTasker, jedoch keine Daten aus Ihrer Konfiguration.
- Fordern Sie bei einer AI-Analyse und deren Speicherung die Zeitzone von „ipinfo.io“ an, damit die Datei mit dem korrekten Datum versehen werden kann. „ipinfo.io“ erfasst Ihre öffentliche IP-Adresse, so wie es jede besuchte Website tut.
- „Problem melden“ öffnet die GitHub-Seite für Problemberichte in Ihrem Browser. „Diagnosedaten kopieren“ fügt lediglich einen Bericht in Ihre Zwischenablage ein, wobei Pfade, Namen und Schlüssel entfernt werden; es werden keine Daten gesendet, und Sie lesen und fügen sie selbst ein.
- Die LAN-Steuerung (MCP) kommuniziert ausschließlich mit Ihrem Telefon in Ihrem lokalen Netzwerk.
- Verwenden Sie api.openai.com, wenn Sie die KI-Analyse mit einem der OpenAi-Modelle nutzen. Die Ausgabe von MapTasker wird zur Analyse per Standard-API-Aufruf an den Server gesendet. Dasselbe gilt für Claude (Anthropic) und Gemini (Google).
- Neue und aktualisierte lokale KI-Modelle werden von „<https://ollama.com/library>“ geladen, wenn die KI-Analyse-Funktion ausgeführt wird.
- Bilder und Videos aus den angegebenen Quellen werden beim Anklicken abgerufen. Die Quellen werden über das HTML-Tag ‚<img src=https://...>‘ in den Beschreibungen von Tasker-Aktionen und TaskerNet-Beschreibungen definiert. Beispiele: imgur.com, YouTube, Dropbox, Google Drive usw.

## Mitwirken

Beiträge sind willkommen! Hier sind einige Möglichkeiten, wie Sie zu MapTasker beitragen können:

**Fehler melden:**

- Wenn Sie einen Fehler finden, öffnen Sie bitte ein Issue auf der [GitHub-Issues-Seite](https://github.com/mctinker/Map-Tasker/issues).
- Fügen Sie so viele Details wie möglich hinzu:
  - Schritte zur Reproduktion des Fehlers.
  - Erwartetes und tatsächliches Verhalten.
  - Ihr Betriebssystem und Ihre Python-Version.
  - MapTasker-Version.
  - Relevante Teile Ihrer Tasker-XML-Datei (falls zutreffend, und stellen Sie sicher, dass keine sensiblen Informationen enthalten sind).
  - Die Datei `maptasker.log`, falls sie mit der Option `-debug` erstellt wurde.

**Verbesserungen vorschlagen:**

- Öffnen Sie ein Issue auf GitHub und beschreiben Sie Ihren Vorschlag.
- Erklären Sie den Anwendungsfall und warum diese Verbesserung von Vorteil wäre.

**Pull Requests:**

- Wenn Sie Code beitragen möchten:
    1. Forken Sie das Repository.
    2. Erstellen Sie einen neuen Branch für Ihr Feature oder Ihre Fehlerkorrektur (z. B. `feature/new-output-format` oder `fix/xml-parsing-error`).
    3. Nehmen Sie Ihre Änderungen vor.
    4. Stellen Sie sicher, dass Ihr Code dem Black-Code-Stil entspricht (wie im Badge angezeigt).
    5. Fügen Sie Tests für Ihre Änderungen im Verzeichnis `tests/` hinzu, falls zutreffend.
    6. Stellen Sie sicher, dass alle Tests bestehen.
    7. Reichen Sie einen Pull Request für den `Master`-Branch ein.

**Code-Stil:**

- Dieses Projekt verwendet [Ruff](https://docs.astral.sh/ruff/formatter/) zur Code-Formatierung. Bitte stellen Sie sicher, dass Ihre Beiträge mit Ruff formatiert sind.

Wir danken Ihnen für Ihre Hilfe bei der Verbesserung von MapTasker!

## Bekannte Probleme

[Taskometer](https://github.com/Taskomater/Tasker-XML-Info)

[©Connor Talbot 2021 für Clippy](https://github.com/con-dog/clippy)

[Ollama](https://ollama.com/), [OpenAi](https://openai.com/), [Claude AI](https://claude.ai), [Gemini AI](https://gemini.google.com/)

[NiceGui](https://nicegui.io/)

[!["Buy Me A Coffee"](../documentation_images/coffee.png)](https://www.buymeacoffee.com/mctinker)
