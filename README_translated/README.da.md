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
![PyPI - License](https://img.shields.io/pypi/l/maptasker)
![](https://tokei.rs/b1/github/mctinker/Map-Tasker)
[![Sourcery](https://img.shields.io/badge/Sourcery-enabled-brightgreen)](https://sourcery.ai)
[![Kode stil: ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)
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

> Denne oversættelse er genereret automatisk. Ved eventuelle afvigelser er den [originale engelske README](../README.md) gældende.

Vis, rediger og analyser dine Tasker-projekter, -profiler, -opgaver og -scener i din browser på din computer (macOS, Windows 11 eller Linux) ved hjælp af Taskers sikkerhedskopi eller eksporterede XML-fil.

Konfigurationskort (Configuration Map)...
![MapTasker-konfigurationskort: et project, dets profiles og dets tasks som et farvekodet, indrykket skitse, med hver tasks nummererede actions og deres indstillinger angivet nedenunder](../documentation_images/intro.png)

Diagramkort (Diagram Map)...
![MapTasker-diagramkort: et project og dets profiles tegnet som kasser med deres tasks nedenunder, og linjer, der viser, hvilken task der kalder hvilken, med én kaldesti fremhævet](../documentation_images/Introd.png)

[[Flere eksempler]](<https://github.com/mctinker/Map-Tasker/wiki#sample-output>)

Dette er et program, der understøtter [Tasker](https://tasker.joaoapps.com/), og som er tiltænkt at køre i en webbrowser (se [Note 1](#1)).

Jeg fandt ud af, at mine Tasker-Projects/-Profiles/-Tasks/-Scenes blev uoverskuelige, og at min telefon var for lille til at navigere i dem. Derfor skrev jeg et Python-program, der giver et komplet kort over hele min konfiguration i min webbrowser, baseret på den Tasker-backup-XML-fil, jeg havde gemt på mit lokale skrivebords-drev.

Over tid har jeg forbedret kortet med mange yderligere muligheder, herunder muligheden for at redigere Tasker-objekter og få en dybdegående analyse af Tasker-konfigurationen.

Taskers backup-fil eller andet Tasker-eksporteret XML kan enten uploades manuelt til din PC/Mac/Linux/cloud-drev, eller dette program kan hente den direkte fra din Android-enhed (se [Note 2](#2)).

## Funktioner

### Vis din konfiguration

- Vælg det ønskede detaljeringsniveau for outputtet, fra et overordnet resumé til et meget detaljeret niveau af din konfiguration.
- Vis kun et enkelt projekt, en profil, en opgave eller en scene ... eller hele XML-konfigurationen.
- Medtag/udelad betingelser for profil og opgave: Tilstande, hændelser osv.
- Du kan enten bare streame alt eller gøre outputtet mere overskueligt ved at justere alle felterne.
- Vis et diagram over hele din Tasker-konfiguration samt et taskflow.
- Ændr udseendet: Vælg mellem 'lyst' og 'mørkt' tema, din foretrukne skrifttype og farverne på de forskellige dele af outputtet.
- Fremhæv projekter, profiler og opgavenavne ved at gøre dem kursive, fede, fremhævede og/eller understregede.
- Inkluder TaskerNet-beskrivelser og/eller Tasker-indstillinger.
- For mere komplekse konfigurationer kan du eventuelt inkludere en ordliste med hurtiglinks til dine projekter, profiler, opgaver og scener.
- Avanceret søgning og struktureret 'Find/Udskift'-funktion.
- Tilføj noter og tags til dine projekter, profiler, opgaver og scener.
- Bestem, 'hvad der udløser handlingen', baseret på en bestemt betingelse (tilstand eller hændelse).

### Rediger og ændr

- Tilføj og rediger projekter, profiler, opgaver og scener.
- Importer et Tasker-objekt fra en anden XML-fil sammen med alle dets afhængigheder.
- Konverter en ældre Scene til et udkast i formatet Scenes V2.
- Administrer de globale variabler: se, hvor hver enkelt er defineret og anvendt, omdøb dem alle, ændr deres værdi og overfør dem til din telefon.
- Udtræk al den tekst, som brugeren læser (tekst i Flash, Notifikationer, Talefunktion, dialogbokse, scenelabels), og organiser den i en tabel, så den kan oversættes eller redigeres. Indsæt derefter den redigerede tekst igen.
- Anvend navngivnings- og struktureringsregler, og opdel et stort projekt i mindre projekter.
- Projektets afhængigheder: Se, hvilke projekter bruger opgaver, scener og globale variabler, der er defineret i andre projekter, og som kun kan udskilles sammen.

### Analyser og kontroller

- Analyser kvaliteten af Tasker XML-filen samt de mange variabler i konfigurationen.
- Find opgaver, der har for mange "handlinger", og som potentielt bør opdeles i flere opgaver, og find opgaver, der er næsten identiske med hinanden.
- Kompatibilitetskontrol: Se, hvilke af dine konfigurations handlinger, begivenheder og tilstande, der er tilføjet i en nyere version af Tasker end den, du bruger, og hvor de bruges.
- Manglende ressourcer: Find de filer, mapper, billeder, lyde, scener og apps, som dine opgaver refererer til, men som ikke findes på din telefon.
- Udfør en gennemgang af alt, hvad en Task bruger uden for Android-enheden, og af hvad der kommer ind udefra.
- Plugin-udfaseringsvejledning: Find de plugins, du bruger, som Tasker nu kan udføre selv, se hvilke indbyggede funktioner der erstatter dem, og hvor pluginnet bruges.
- Tjekliste til ny telefon: alt hvad du skal installere, give tilladelser til, indtaste og aktivere på din nye telefon, sammenlignet med den telefon, du allerede har konfigureret, og din fremgang gemmes løbende.
- AI-analyse: Analyser et specifikt projekt, en profil, en opgave eller en scene ved hjælp af enten den serverbaserede ChatGPT/Claude/Gemini eller de lokalt installerede Llama-modeller (via Ollama).
- Sammenlign en XML-fil med den indlæste XML-fil, vis en liste over ændringer siden en bestemt dato, og udfør en tendensanalyse for at se, om din kode er blevet bedre (eller ej).
- Gennemgå logikken i en Task, og sammenlign en kørsel med en anden.
- Find ud af, hvad der dræner batteriet.

### Arbejd med din Android-enhed.

- Brug den eksporterede XML-fil, eller hent XML-filen direkte fra din Android-enhed til konfigurationsafbildningen.
- Send projekter, profiler, opgaver og scener tilbage til Tasker på din Android-enhed.
- Kør en live-overvågning på Android-enheden for at se, hvilke profiler og opgaver der aktiveres.
- Søg efter opdateringer til projekter, profiler og opgaver i TaskerNet, og installer dem, hvis de er tilgængelige.
- Med Tasker 6.8.1 beta eller nyere kan du parre denne computer med din telefon for at bruge Taskers "Control over LAN" (MCP), og køre de tilhørende værktøjer fra en konsol, der spørger, før der foretages ændringer på din telefon.

### Kør den, som du ønsker

- Kommandolinje- eller GUI-grænseflade. Funktionerne Sundhedstjek, Sammenlign, Ændringer siden, Tendens og Eksport kan også køres uden vindue, f.eks. som en del af et natligt tjek (se [Rapporter fra kommandolinjen](#reports-from-the-command-line)).
- Gem og gendan indstillinger for kørsel.
- Automatisk detektering af nye versioner og valgfri installation.
- Kopiér diagnostikdata. Under "Rapportér problem" kopieres version, system og nylige problemer til din udklipsholder, hvor dine stier, navne og nøgler er fjernet, så en fejlrapport indeholder de oplysninger, der er nødvendige for at finde årsagen.

## Programafhængigheder

### - Python version 3.11 eller nyere

### - Fuld eller delvis Tasker-XML-fil: backup.xml eller en anden Tasker-eksporteret XML-fil

&nbsp;&nbsp;&nbsp;Du vil blive bedt om at finde og angive din Tasker-eksporterede XML-fil (f.eks. backup.xml) på dit skrivebord, oprettet af Tasker version 5 eller version 6. Du kan også valgfrit hente den direkte fra din Android-enhed (se [Note 2](#2)).

### - AI-analyse

&nbsp;&nbsp;&nbsp;Dette kræver en gyldig API-nøgle, hvis du bruger den serverbaserede analyse, og/eller at Ollama er installeret til lokal analyse (se [Note 3](#3)).

## Installation

Dette program og alle dets forudsætninger vil kræve omkring 230 MB plads. Det anbefales at installere det i et virtuelt miljø (valgmulighed 2).

| | pip| uv |
|---|---|---|
| Installer| `python -m pip install maptasker -U` | `uv add maptasker` |
| Installer med AI-analyse| `python -m pip install "maptasker[ai]" -U` | `uv add "maptasker[ai]"` |
| Kør| `maptasker` | `uv run maptasker` |

AI-analysefunktionerne kræver yderligere biblioteker (OpenAI, Anthropic, Google og Ollama). MapTasker installerer dem ikke automatisk; hvis du ønsker at bruge dem, skal du installere MapTasker med den ekstra komponent `ai`, som vist i den anden række.

### Installerer i et virtuelt miljø

`xxx` er den mappe, hvor du vil oprette det virtuelle miljø.

2- For at installere det i et virtuelt miljø, skal du indtaste følgende kommando i Terminal/kommandoprompt:

```
cd xxx
python -m venv venv
source venv/bin/activate          # macOS/Linux
venv\Scripts\activate             # Windows
pip install maptasker
```

  ...eller...

```
cd xxx
uv venv
source .venv/bin/activate         # macOS/Linux
.venv\Scripts\activate            # Windows
uv pip install maptasker
```

## Anvendelse

### Kom hurtigt i gang

1. Kør `maptasker` (eller `uv run maptasker`). Et browservindue åbnes i MapTasker-vinduet på `http://127.0.0.1:8080`, eller på den næste ledige port, hvis port 8080 allerede er i brug.
2. Indlæs en konfiguration under **Udførelse** i panelet til højre:
   - **Vælg lokal XML-fil**: Vælg en Tasker-sikkerhedskopi eller eksporteret XML-fil på denne computer.
   - **Indlæs eksempelkonfiguration**: en fiktiv sikkerhedskopi, som du kan bruge til at se, hvordan programmet fungerer, hvis du ikke har nogen egne konfigurationer.
   - **Hent XML-fil fra Android-enhed**: Hent den fra din telefon (se [Note 2](#2)).
3. Klik på **Kort**, **Diagram** eller **Træ** under **Visningsindstillinger**. Indstillingerne i venstre side (detaljeringsgrad, betingelser, navne, skrifttype) bestemmer, hvad der vises.
4. Skriv **Find en kommando...** øverst i højre panel for at finde de andre værktøjer, f.eks. Sundhedstjek, Kompatibilitetstjek eller Manglende ressourcer.

### Rapporter fra kommandolinjen<a id="reports-from-the-command-line"></a>

Health Check, Compare, Changes Since, Export og en mappeovervågning (watch) kører uden vindue, så en natlig Tasker-backup kan kontrolleres automatisk (fra `cron`, Jobplanlæggeren, `launchd` eller et CI-job):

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

- **`-file`** opretter en sikkerhedskopi eller bruger en mappe (den nyeste `.xml`-fil i mappen anvendes). **`-outdir`** bestemmer, hvor filerne gemmes, og **`-save`** gemmer også rapporten som en fil, ligesom vinduet gør.
- **Rapporten – og kun rapporten – sendes til standardoutput**; alt andet sendes til standardfejl, så `maptasker -healthcheck -file backup.xml > report.txt` genererer en ren rapport.

- **Historikken.** En indlæst sikkerhedskopi registreres i konfigurationshistorikken, som `-changes_since` bruger.
  - `-watch FOLDER` registrerer hver ny, komplet sikkerhedskopi, der vises i `FOLDER`, og daterer dem efter filens dato, så historikken fyldes op på de dage, hvor du ikke åbner MapTasker.
  - `-watch FOLDER -once` udføres én gang, for en planlagt opgave.
  - Historikken gemmes i en mappe med navnet `MapTasker_Timeline` i den mappe, hvor MapTasker kører. Derfor bør en planlagt opgave bruge `-history_dir` til at referere til den samme mappe, som vinduet bruger.

- **Intet andet ændres.** Disse kørsler åbner aldrig en browser og ændrer aldrig de indstillinger, som vinduet gemmer.

- **Afslutningskoder** giver et script mulighed for at reagere på resultatet:

  | Kode | Betydning |
  |---|---|
  | 0 | Færdig, og der var intet at rapportere |
  | 10 | Rapporten fandt noget: Health Check-fejl (`-fail_on warning` for at inkludere advarsler, `-fail_on never` for at ignorere dem), eller forskelle |
  | 11 | `-changes_since` havde ingen tidligere konfiguration at sammenligne med (det første kørsel starter historikken) |
  | 1 | Programfejl |
  | 2 | En fil kunne ikke skrives (herunder en `-outdir`-mappe, der ikke kan bruges), eller output kunne ikke oprettes |
  | 3 | Filen er ikke en gyldig Tasker-backup |
  | 5 | Det ønskede enkelte Project, Profile eller Task (`-project`, `-profile` eller `-task`) blev ikke fundet |
  | 6 | Ingen fil blev angivet, eller filen/mappen findes ikke |
  | 7 | Ugyldig indstilling, såsom en forkert farve, en ukendt `-fail_on`-værdi, eller sammenligning af en fil med sig selv |
  | 8 | Anmodningen til Android-enheden, der kører Tasker-serveren, mislykkedes |

## Programoutput

MapTasker genererer en række outputfiler, både på skrivebordet og på Android-enheden.

Se [wikien](https://github.com/mctinker/Map-Tasker/wiki/Generated-Output) for en komplet liste over MapTaskers genererede output.

## Flere: [[Runtime-indstillinger]](https://github.com/mctinker/Map-Tasker/wiki/Runtime-Options)&nbsp;&nbsp;&nbsp;[[Eksempel på output]](https://github.com/mctinker/Map-Tasker/wiki#sample-output)

## Projektstruktur

Et kort overblik over de vigtigste filer og deres formål:

- `maptasker/`: Indeholder den kerneapplikationskode.
  - `maptasker/src/`: De primære Python-kildefiler for MapTaskers logik, organiseret i underpakker efter lag.
    (et lag kan kun importere de, der er under det; `lint-imports` håndhæver dette):
    - `gui/`: NiceGUI's vinduer, dialoger og deres eventhåndter.
    - `device/`: Hvad MapTasker gør på Android-enheden, via Taskers HTTP-server.
    - `mapops/`: masse-erstatning, refaktorering, reparation, gendannelse og udarbejdelse; samt TaskerNet og værktøjerne til at sikre klarhed.
    - `analysis/`: spørgsmål, der kun kan læses, og som er stillet i forbindelse med en konfiguration.
    - `mapgen/` og `edit/`: Indlæsning af en backup og opbygning af kortet ud fra den, samt brug af redigeringsværktøjerne til opgaver, profiler, projekter og scener.
    - `core/`: tilstand, Tasker-handlingsarkivet og fælles værktøjer.
    - `mapit.py`, `progargs.py`, `runcli.py`, `rungui.py`, `clireports.py`: de indgangspunkter.
  - `maptasker/assets/`: Statiske ressourcer som ikoner, billeder og JSON-data, som anvendes af applikationen.
  - `maptasker/locale`: Sprogfiler til oversættelser.
- `documentation_images/`: Billeder, der er brugt i denne README og anden dokumentation.
- `tools/`: Værktøjer, der blev brugt under udviklingen.
- `tests/`: Indeholder testscripts og relaterede filer til at sikre kodekvalitet.
- `maptasker/main.py`: Det indgangspunkt, der ligger bag kommandoen `maptasker`. Fra en klonet repository, skal du køre `python -m maptasker.main`.
- `LICENSE`: Licensfilen for projektet (MIT-licensen).
- `README.md`: Denne fil.
- `Changelog.md`: En log over de ændringer, der er foretaget i hver version.
- `pyproject.toml`: Projektdetaljer og konfiguration af bygge-systemet.

## Licens

Dette projekt er licenseret under [MIT-licensen](../LICENSE).

MIT-licensen er en tilladende fri software-licens, der stammer fra Massachusetts Institute of Technology (MIT). Som en tilladende licens sætter den kun meget begrænsede restriktioner på genbrug og har derfor høj licenskompatibilitet.

Kort sagt betyder det, at du er fri til at:

- **Bruge**: Bruge softwaren til ethvert formål (kommercielt eller privat).
- **Ændre**: Ændre softwaren.
- **Distribuere**: Distribuere den originale eller ændrede software.
- **Underlicensere**: Underlicensere softwaren.

Du skal:

- **Inkludere copyright**: Inkludere den oprindelige copyright-meddelelse og selve licensen i enhver væsentlig del af softwaren.

Softwaren leveres "SOM DEN ER", uden nogen form for garanti. For den fulde licenstekst, se venligst filen [LICENSE](../LICENSE).

## Fejlfinding og ofte stillede spørgsmål

**S: Diagrammet `MapTasker_Map.txt` ser forkert justeret ud i Notesblok på Windows.**

S: Notesblok håndterer måske ikke mellemrum i denne fil korrekt.

Det anbefales at bruge en anden teksteditor såsom Notepad++, VS Code eller Typepad (og sætte den som standard for `.txt`-filer). Sørg for, at 'tekstombrydning' er slået fra, og at der bruges en monospace-skrifttype.

**S: Hvordan henter jeg Tasker-XML-filen direkte fra min Android-enhed?**

S: Forudsætninger:

1- Browseren og Android-enheden skal være på samme lokale netværk.

2- Følgende to eksempel-Tasker-projekter skal være installeret på din Android-enhed, og alle profiler i dem skal være aktiverede:

  [Tasker-projektet 'Http Server Example'](https://taskernet.com/shares/?user=AS35m8ne7oO4s%2BaDx%2FwlzjdFTfVMWstg1ay5AkpiNdrLoSXEZdFfw1IpXiyJCVLNW0yn&id=Project%3AHttp+Server+Example)  
  [Tasker-projektet 'Tasker HTTP API'](https://taskernet.com/shares/?user=AS35m8l2%2FwhEId3sxz1jQWC8bgdrFTfNum%2BukXm6kwMk%2F4aLMYkmj8YbXhSTAjxapw%3D%3D&id=Project%3ATasker+HTTP+API)

Yderligere detaljer findes i afsnittet [Note 2](#2) i denne README-fil.

**S: Diagramforbindelser er forkert justeret for navne på kinesisk, koreansk eller japansk.**

S: Dette er et kendt problem relateret til skrifttypemetrikker for disse sprog i diagram-biblioteket.

**S: Hvorfor er visse Task-actions og Profile-states/events ikke tilgængelige til redigering/tilføjelse?

S: I visse tilfælde kræver disse actions, events eller states oplysninger, der kun er tilgængelige på Android og/eller i Tasker selv. At tillade redigering af disse ville resultere i en ufuldstændig Task eller Profile, hvilket ville forårsage en Tasker-fejl.

## Noter

Detaljer om nogle af de punkter, der er nævnt i afsnittet "Fejlfinding og ofte stillede spørgsmål", er bevaret her for yderligere kontekst.

### 1
**Specifikt for Windows 11:**

- Kun Windows 11 understøttes. Ingen tidligere versioner af Windows understøttes.
- Ved visningsproblemer med `MapTasker_Map.txt` i Notesblok, brug en alternativ teksteditor som Typepad og sæt den som standard for `.txt`-filer.

### 2
**Direkte hentning af XML fra Android:**

For at hente Tasker-XML-filen direkte:

- Sørg for, at både din computer og din Android-enhed er på det samme lokale netværk, og at Tasker kører.
- Både Tasker-projektet ['Http Server Example'](https://taskernet.com/shares/?user=AS35m8ne7oO4s%2BaDx%2FwlzjdFTfVMWstg1ay5AkpiNdrLoSXEZdFfw1IpXiyJCVLNW0yn&id=Project%3AHttp+Server+Example) og Tasker-projektet ['Tasker HTTP API'](https://taskernet.com/shares/?user=AS35m8l2%2FwhEId3sxz1jQWC8bgdrFTfNum%2BukXm6kwMk%2F4aLMYkmj8YbXhSTAjxapw%3D%3D&id=Project%3ATasker+HTTP+API) skal være installeret og aktiveret på Android-enheden, og serveren skal være startet. Husk at køre opgaven "Opdater GD HTTP-info", og (kun første gang) indtaste dit Google Drive-id, når du bliver bedt om det.
  - BEMÆRK: MapTasker har mulighed for at installere eksemplet 'Http Server' for dig. Du kan finde denne mulighed under panelet 'HENT XML FRA ANDROID-ENHEDEN'. Men du *skal* have 'Tasker HTTP API' forudinstalleret, for at dette kan fungere.
- Når XML-filen er hentet, gemmes den på din skrivebord, og du behøver ikke at hente den igen, medmindre den er blevet ændret.
- Før du kan bruge forskellige andre funktioner i MapTasker, vil du blive bedt om at give tilladelse på din Android-enhed til at aktivere den pågældende funktion.

### 3
**AI-understøttelse**

AI-analyse er kun tilgængelig via den grafiske brugergrænseflade. Du kan kun køre en analyse ved brug af et enkelt Project, Profile, Task eller Scene. Understøttelse er tilgængelig for serverbaseret OpenAi (ChatGPT), Gemini og Anthropic, samt lokalt baserede Llama-modeller.

Llama-baserede modeller understøttes via [Ollama](https://ollama.com/), som du manuelt skal downloade, installere og køre én gang for at opsætte serveren på dit skrivebord. MapTasker vil dynamisk indlæse Llama-modellerne for dig, hvis de ikke allerede er indlæst.

De understøttende AI-biblioteker (OpenAI, Anthropic, Google og Ollama) er ikke installeret sammen med MapTasker, og MapTasker installerer dem aldrig automatisk for dig. Hvis du ønsker AI-analyse, skal du installere MapTasker med den ekstra `ai`-pakke (`pip install "maptasker[ai]"` eller `uv add "maptasker[ai]"`). Hvis du kører en analyse uden det nødvendige bibliotek, viser MapTasker en advarsel, der angiver det manglende bibliotek og kommandoen til at installere det. På denne måde undgår du unødvendig belastning, hvis du ikke planlægger at bruge AI.

## Forbehold ved redigering og analyse af applikationen
**MapTasker-forbehold ved redigering og analyse**

Se dokumentet [Caveats](https://github.com/mctinker/Map-Tasker/blob/Master/caveats.md) for yderligere oplysninger.

## To-do-liste (i ingen bestemt rækkefølge)

- [x] Live Run Monitor: strøm live, hvilke Profiles og Tasks der udløses på telefonen, og markér dem i Diagram-visningen

- [ ] Forklaringer i almindeligt sprog i Map'en: en AI-skrevet, cachelagret og redigerbar en-linjes opsummering af hver Profile og Task

- [x] Indgående lager, der er analogt med det udgående lager, men for varer, der kommer ind.

- [x] Regler for navngivning og struktur

- [ ] Sammenlægning af tre forskellige sikkerhedskopier for at kombinere dem

- [ ] Varmekort til at visualisere aktuelle brandudbrud over en periode, viser, hvor brandene opstår.

## Erklæring om privatliv

Der indsamles og sendes ingen oplysninger overhovedet via netværket til mig eller nogen anden tredjepart, bortset fra det, der er anført nedenfor (netværkstrafik).

Dine AI API-nøgler gemmes i dit operativsystems nøglelager (Keychain på macOS, Credential Manager på Windows, Secret Service på Linux). Kun en maskine uden nøglelager får i stedet en fil, som gemmes i din egen konfigurationsmappe og kun er tilgængelig for dig.

Når du rapporterer en fejl, vil du højst sandsynligt blive bedt om at angive output-logfilen for fejlen samt din XML-fil, som begge udelukkende bruges til at fejlfinde programmet og derefter slettes med det samme.

Netværkstrafikken er som følger:

- Lokal LAN-trafik, når XML hentes direkte fra din Android-enhed.
- Ved opstart, én gang om dagen, kontrolleres på pypi.org for at se, om en ny version er tilgængelig.
- Opdater programmet fra pypi.org (via `pip`), hvis 'Opdater' er valgt i brugergrænsefladen.
- Læs filen 'Changelog.md' fra '<https://github.com/mctinker/Map-Tasker>', hvis "Hvad er nyt" er valgt i brugergrænsefladen.
- Når du tjekker TaskerNet for opdateringer, kan du bede 'taskernet.com' om at dele et projekt, en profil eller en opgave. Anmodningen indeholder adressen på det delte element samt MapTaskers navn og version, men ingen data fra din konfiguration.
- Anmod om din tidszone fra 'ipinfo.io', når en AI-analyse gemmes, så filen kan tidsstemples. 'ipinfo.io' får adgang til din offentlige IP-adresse, ligesom enhver anden hjemmeside, du besøger.
- 'Rapporter problem' åbner siden med GitHub-problemer i din browser. 'Kopiér diagnosticeringsdata' placerer blot en rapport i din udklipsholder, hvor stier, navne og nøgler er fjernet; der sendes intet, og du skal selv læse og indsætte den.
- Styr via LAN (MCP) – kommunikerer kun med din telefon på dit lokale netværk.
- Brug api.openai.com, når du anvender AI-analyse med en af OpenAi-modellerne. MapTaskers output sendes til serveren via standard-API-kaldet til analyse. Det samme gælder for Claude (Anthropic) og Gemini (Google).
- Nye og opdaterede lokale AI-modeller indlæses fra '<https://ollama.com/library>', når funktionen AI-analyse køres.
- Billed- og videokilder, der er angivet via HTML-tagget '<img src=https://...>' i Tasker-handlingsetiketter og TaskerNet-beskrivelser, vil blive åbnet, når der klikkes på dem. Eksempler: imgur.com, Youtube, Dropbox, Google Drive osv.

## Bidrag

Bidrag er velkomne! Her er nogle måder, du kan bidrage til MapTasker på:

**Rapportering af fejl:**

- Hvis du finder en fejl, åbn venligst et issue på [GitHub Issues-siden](https://github.com/mctinker/Map-Tasker/issues).
- Inkluder så mange detaljer som muligt:
  - Trin til at genskabe fejlen.
  - Forventet adfærd og faktisk adfærd.
  - Dit operativsystem og Python-version.
  - MapTasker-version.
  - Relevante dele af din Tasker-XML-fil (hvis relevant, og sørg for, at ingen følsomme oplysninger er inkluderet).
  - `maptasker.log`-filen, hvis den er genereret med `-debug`-indstillingen.

**Forslag til forbedringer:**

- Åbn et issue på GitHub og beskriv dit forslag.
- Forklar anvendelsesformålet, og hvorfor denne forbedring ville være en fordel.

**Pull Requests:**

- Hvis du vil bidrage med kode:
    1. Fork repositoriet.
    2. Opret en ny branch til din funktion eller fejlrettelse (f.eks. `feature/new-output-format` eller `fix/xml-parsing-error`).
    3. Foretag dine ændringer.
    4. Sørg for, at din kode følger Black-kodestilen (som angivet af badge'et).
    5. Tilføj tests for dine ændringer i mappen `tests/`, hvis relevant.
    6. Sørg for, at alle tests bestås.
    7. Indsend en pull request til `Master`-branchen.

**Kodestil:**

- Dette projekt bruger [Ruff](https://docs.astral.sh/ruff/formatter/) til kodeformatering. Sørg venligst for, at dine bidrag er formateret med Ruff.

Vi værdsætter din hjælp til at gøre MapTasker bedre!

## Kendte problemer

[Taskometer](https://github.com/Taskomater/Tasker-XML-Info)

[©Connor Talbot 2021 for Clippy](https://github.com/con-dog/clippy)

[Ollama](https://ollama.com/), [OpenAi](https://openai.com/), [Claude AI](https://claude.ai), [Gemini AI](https://gemini.google.com/)

[NiceGui](https://nicegui.io/)

[!["Buy Me A Coffee"](../documentation_images/coffee.png)](https://www.buymeacoffee.com/mctinker)
