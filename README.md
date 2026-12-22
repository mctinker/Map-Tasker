<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./documentation_images/maptasker_logo_dark.png">
    <img src="./documentation_images/maptasker_logo_light.png" alt="MapTasker">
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
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)
[![pytest](https://img.shields.io/badge/tested%20with-pytest-blue?logo=pytest)](https://docs.pytest.org/)
[!["Buy Me A Coffee"](./documentation_images/coffee.png)](https://www.buymeacoffee.com/mctinker)

</div>

<p align="center">
  <b>Read this in:</b>
  <a href="README.md">English</a> •
  <a href="README_translated/README.zh-CN.md">简体中文</a> •
  <a href="README_translated/README.es.md">Español</a> •
  <a href="README_translated/README.hi.md">हिन्दी</a> •
  <a href="README_translated/README.fr.md">Français</a> •
  <a href="README_translated/README.ar.md">العربية</a> •
  <a href="README_translated/README.de.md">Deutsch</a> •
  <a href="README_translated/README.da.md">Dansk</a> •
  <a href="README_translated/README.fi.md">Suomi</a> •
  <a href="README_translated/README.ru.md">Русский</a> •
  <a href="README_translated/README.ko.md">한국어</a> •
  <a href="README_translated/README.ja.md">日本語</a>
</p>

---

# MapTasker

Display, edit and analyze your Tasker Projects, Profiles, Tasks and Scenes in your desktop browser (macOS, Windows 11 or Linux), from Tasker's backup or exported XML file.

Configuration Map...
![MapTasker configuration map: a project, its profiles and its tasks as a color-coded indented outline, with each task's numbered actions and their settings listed beneath it](./documentation_images/intro.png)

Diagram Map...
![MapTasker diagram map: a project and its profiles drawn as boxes with their tasks below, and lines tracing which task calls which, with one call path highlighted](./documentation_images/Introd.png)

[[More Samples]](<https://github.com/mctinker/Map-Tasker/wiki#sample-output>)

This is an application in support of [Tasker](https://tasker.joaoapps.com/) that is intended to run on in a web browser (see [Note 1](#1)).

I found that my Tasker Projects/Profiles/Tasks/Scenes were becoming unmanageable, and my phone was too small to navigate over my Projects, Profiles, Tasks, and Scenes.  So I wrote a Python program to provide a complete map of my entire configuration in my web browser based on my Tasker backup XML file that I saved to my local desktop drive.

Over time, I refined the map by providing many additional options, including the ability to edit Tasker objects, provide in-depth analysis of the Tasker configuration, and interact directly with Tasker on the Android device.

The Tasker backup or other Tasker exported XML can either be manually uploaded to your PC/Mac/Linux/cloud drive, or this program can retrieve it directly from your Android device (see [Note 2](#2)).

## Features

### See your configuration

- Your choice of output detail level, from a summary overview to a very detailed level of your configuration.
- Display just a single Project, Profile, Task, or Scene...or the entire XML configuration.
- Include/exclude Profile and Task conditions: States, Events, etc.
- Just stream everything or make the output "pretty" by aligning all of the fields.
- Display a diagram of your entire Tasker configuration as well as a Task Flow.
- Change the appearance: select 'light', or 'dark' modes, your favorite font, and the colors of the various parts of the output.
- Accent Project, Profile and Task names by making them italicized, bold, highlighted and/or underscored.
- Include TaskerNet descriptions and/or Tasker preferences.
- For complex configurations, optionally include a dictionary of hotlinks to your Projects, Profiles, Tasks and Scenes.
- Enhanced search and structured 'Find/Replace'.
- Add notes and tags to your Projects, Profiles, Tasks and Scenes.
- Determine 'what fires when', based on a specific condition (state or event).

### Edit and change

- Add and Edit Projects, Profiles, Tasks, and Scenes.
- Import a Tasker object from another XML file, along with all of its dependencies.
- Convert a legacy Scene into a Scenes V2 draft.
- Manage the global variables: see where each is set and read, rename one everywhere, change its value, and send it to your phone.
- Pull out every piece of text a person reads (Flash, Notify, Say, dialogs, Scene labels) as a table to translate or edit, and put the edited text back.
- Apply naming and structure rules, and split a large Project into smaller ones.
- Project Dependencies: see which Projects use Tasks, Scenes and global variables that live in other Projects, and which can only be split out together.

### Analyze and check

- Analyze the health of the Tasker XML as well as the numerous variables throughout the configuration.
- Identify Tasks that have too many 'actions', and which should potentially be broken up into multiple Tasks, and find Tasks that are near-duplicates of one another.
- Compatibility Check: see which of the actions, events and states your configuration uses came in with a newer Tasker than the one you target, and every place each is used.
- Missing Resources: find the files, folders, images, sounds, Scenes and apps your Tasks refer to that are not on your phone.
- Take an inventory of everything a Task uses outside of the Android device, and of what comes in from outside.
- Plugin Retirement Advisor: find the plugins you use that Tasker now does itself, which built-in replaces each, and where the plugin is used.
- New-Phone Checklist: everything to install, grant, enter and enable on a new phone, checked against the phone you have set up, with your progress saved.
- Ai Analysis option to analyze a specific Project, Profile, Task or Scene using either the server-based ChatGPT/Claude/Gemini or the local-based Llama (via Ollama) supported models.
- Compare an XML file against the loaded XML, list changes since a specific date, and perform a trend analysis to see if your code is improving (or not).
- Step through the logic of a Task, and compare one run against another.
- Identify what is hard on your battery.

### Work with your Android device

- Use exported XML or fetch the XML directly from your Android device for the configuration mapping.
- Send Projects, Profiles, Tasks and Scenes back to Tasker on your Android device.
- Run a live monitor on the Android device to see which Profiles and Tasks fire.
- Check TaskerNet for updates to Projects, Profiles, and Tasks, and apply them if available.
- With Tasker 6.8.1 beta or later, pair this computer with your phone for Tasker's Control over LAN (MCP), and run its tools from a console that asks before anything that could change your phone.

### Run it your way

- Command line or GUI interface.  Health Check, Compare, Changes Since, Trend and Export also run with no window, for a nightly check (see [Reports from the command line](#reports-from-the-command-line)).
- Save and restore runtime settings.
- Automatic update detection and optional installation of new versions.
- Copy Diagnostics, under Report Issue, puts the version, system and recent problems on your clipboard with your paths, names and keys removed, so a bug report arrives with what is needed to find the cause.

## Program Dependencies

### - Python version 3.11 or higher

### - Tasker full or partial XML file: backup.xml or other Tasker exported XML file

&nbsp;&nbsp;&nbsp;You will be prompted to locate and identify your Tasker exported XML file (e.g. backup.xml) on your desktop, created by Tasker version 5 or version 6.  Optionally, you can retrieve it directly from your Android device.  And you can interact directly with Tasker on the Android device  (see [Note 2](#2)).

### - Ai Analysis

&nbsp;&nbsp;&nbsp;This requires a valid API key if using the server-based analysis and/or Ollama to be installed for local analysis  (See [Note 3](#3)).


## Installation

It is recommended that you install MapTasker into a virtual environment (see below).  Enter one of the following into the Terminal/Command Prompt:

| | pip | uv |
|---|---|---|
| Install | `python -m pip install maptasker -U` | `uv add maptasker` |
| Install with AI Analysis | `python -m pip install "maptasker[ai]" -U` | `uv add "maptasker[ai]"` |
| Run | `maptasker` | `uv run maptasker` |

The AI analysis features need extra libraries (OpenAI, Anthropic, Google and Ollama).  MapTasker does not install them for you; if you want them, install MapTasker with the `ai` extra, as in the second row.

### Installing into a virtual environment

`xxx` is a directory into which you want to set up the virtual environment.

via pip...

```
cd xxx
python -m venv venv
source venv/bin/activate          # macOS/Linux
venv\Scripts\activate             # Windows
pip install maptasker
```

...or via uv...

```
cd xxx
uv venv
source .venv/bin/activate         # macOS/Linux
.venv\Scripts\activate            # Windows
uv pip install maptasker
```

## Usage

### Quick start

1. Run `maptasker` (or `uv run maptasker`).  A browser tab opens on the MapTasker window, at `http://127.0.0.1:8080`, or the next free port if 8080 is in use.
2. Load a configuration, under **Execution** in the panel on the right:
   - **Get Local XML File**: pick a Tasker backup or exported XML file on this computer.
   - **Load Demo Configuration**: a made-up backup to look around with, if you have none to hand.
   - **Get XML from Android Device**: fetch it from your phone (see [Note 2](#2)).
3. Click **Map**, **Diagram** or **Tree** under **Display Views**.  The options on the left (detail level, conditions, names, font) shape what is shown.
4. Type in **Find a command...** at the top of the right-hand panel to find any of the other tools, such as Health Check, Compatibility Check or Missing Resources.

### Reports from the command line<a id="reports-from-the-command-line"></a>

Health Check, Compare, Changes Since, Trend, Export, the text table and a folder watch run with no window, so a nightly Tasker backup can be checked automatically (from `cron`, Task Scheduler, `launchd` or a CI job):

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

- **`-file`** takes a backup, or a folder (the newest `.xml` in it is used).  `-outdir` chooses where files are written, and `-save` also saves the report as a file, as the window does.
- **The report, and only the report, goes to standard output**; everything else goes to standard error, so `maptasker -healthcheck -file backup.xml > report.txt` is a clean report.

- **The history.**  A backup that is loaded is recorded in the configuration history, which is what `-changes_since` reads.  
  - `-watch FOLDER` records each new, complete backup that appears in `FOLDER`, dated by the file, so the history fills up on days you never open MapTasker; 
  - `-watch FOLDER -once` looks a single time, for a scheduled job.  
  - The history is kept in a `MapTasker_Timeline` folder in the directory MapTasker is run from, so a scheduled job should use `-history_dir` to point at the same one the window uses.

- **Nothing else changes.**  These runs never open a browser and never rewrite the settings the window keeps.

- **Exit codes** let a script act on the result:

  | Code | Meaning |
  |---|---|
  | 0 | Done, and there was nothing to report |
  | 10 | The report found something: Health Check errors (`-fail_on warning` to include warnings, `-fail_on never` to ignore them), or differences |
  | 11 | `-changes_since` had no earlier configuration to compare against (the first run starts the history) |
  | 1 | Program error |
  | 2 | A file could not be written (including an `-outdir` folder that cannot be used), or the output could not be built |
  | 3 | The file is not a valid Tasker backup |
  | 5 | The single Project, Profile or Task requested (`-project`, `-profile` or `-task`) was not found |
  | 6 | No file was given, or the file or folder does not exist |
  | 7 | Invalid option, such as a bad color, an unknown `-fail_on` value, or comparing a file with itself |
  | 8 | The request to the Android device running the Tasker server failed |

## Program Output

MapTasker generates a number of output files, both on the desktop and on the Android device.

Refer to the [wiki](https://github.com/mctinker/Map-Tasker/wiki/Generated-Output) for a complete list of all MapTasker generated output.


## More: [[Runtime Options]](https://github.com/mctinker/Map-Tasker/wiki/Runtime-Options)&nbsp;&nbsp;&nbsp;[[Sample Output]](https://github.com/mctinker/Map-Tasker/wiki#sample-output)

## Project Structure

A brief overview of the main files and their purpose:

- `maptasker/`: Contains the core application code.
  - `maptasker/src/`: The main Python source files for MapTasker's logic, in sub-packages by layer
    (a layer may import only the ones below it; `lint-imports` enforces it):
    - `gui/`: the NiceGUI windows, dialogs and their event handlers.
    - `device/`: what MapTasker does on the Android device, through Tasker's HTTP server.
    - `mapops/`: bulk replace, refactor, repair, restore and draft; the TaskerNet and readiness tools.
    - `analysis/`: read-only questions asked of a configuration.
    - `mapgen/` and `edit/`: loading a backup and building the Map from it, and the Task, Profile, Project and Scene editors.
    - `core/`: run state, the Tasker action tables and shared utilities.
    - `mapit.py`, `progargs.py`, `runcli.py`, `rungui.py`, `clireports.py`: the entry points.
  - `maptasker/assets/`: Static assets like icons, images, and JSON data used by the application.
  - `maptasker/locale`: language files for translations.
- `documentation_images/`: Images used within this README and other documentation.
- `tools/`: Utilities used during development.
- `tests/`: Contains test scripts and related files for ensuring code quality.
- `maptasker/main.py`: The entry point behind the `maptasker` command. From a cloned repository, run `python -m maptasker.main`.
- `LICENSE`: The MIT License file for the project.
- `README.md`: This file.
- `Changelog.md`: A log of changes made in each version.
- `pyproject.toml`: Project metadata and build system configuration.

## License

This project is licensed under the [MIT License](./LICENSE).

The MIT License is a permissive free software license originating at the Massachusetts Institute of Technology (MIT). As a permissive license, it puts only very limited restriction on reuse and has, therefore, high license compatibility.

In brief, this means you are free to:

- **Use**: Use the software for any purpose (commercial or private).
- **Modify**: Modify the software.
- **Distribute**: Distribute the original or modified software.
- **Sublicense**: Sublicense the software.

You must:

- **Include Copyright**: Include the original copyright notice and the license itself in any substantial portions of the software.

The software is provided "AS IS", without warranty of any kind. For the full license text, please see the [LICENSE](./LICENSE) file.

## Troubleshooting and FAQ

**Q: The `MapTasker_Map.txt` diagram looks misaligned in Notepad on Windows.**

A: Notepad may not handle spacing correctly for this file.

It's recommended to use a different text editor like Notepad++, VS Code, or Typepad (and set it as your default for `.txt` files). Ensure 'text-wrap' is off and a monospace font is used.

**Q: How do I get MapTasker to interact directly with my Android device?**

A: Prerequisites:

1- Browser and Android device on the same local network.

2- The following two sample Tasker projects on your target Android device, both of which must be installed with all Profiles enabled:

  ['Http Server Example' Tasker Project](https://taskernet.com/shares/?user=AS35m8ne7oO4s%2BaDx%2FwlzjdFTfVMWstg1ay5AkpiNdrLoSXEZdFfw1IpXiyJCVLNW0yn&id=Project%3AHttp+Server+Example)  
  ['Tasker HTTP API' Tasker Project](https://taskernet.com/shares/?user=AS35m8l2%2FwhEId3sxz1jQWC8bgdrFTfNum%2BukXm6kwMk%2F4aLMYkmj8YbXhSTAjxapw%3D%3D&id=Project%3ATasker+HTTP+API)

Further details are available in the [Note 2](#2) section of this README.

**Q: Diagram connectors are misaligned for names in Chinese, Korean, or Japanese.**

A: This is a known issue related to font metrics for these languages in the diagramming library.

**Q: Why are some Task actions and Profile states/events not available for edit/addition?**

A: In some cases, these actions, events, or states require information that is only available on Android and/or within Tasker, itself.  Allowing an edit for these would result in an incomplete Task or Profile, causing a Tasker failure. 

## Notes

Details for some of the points mentioned in the "Troubleshooting and FAQ" section are preserved here for additional context.

### 1
**Windows 11 Specifics:**

- Only Windows 11 is supported.  Any earlier versions of Windows are not supported.
- For `MapTasker_Map.txt` display issues in Notepad, use an alternative text editor like Typepad and set it as default for `.txt` files.

### 2
**Direct XML Retrieval from Android:**

To retrieve the Tasker XML file directly, and interact directly with Tasker for other MapTasker features:

- Ensure both desktop and Android devices are on the same local network and that Tasker is running.
- The ['Http Server Example' Tasker Project](https://taskernet.com/shares/?user=AS35m8ne7oO4s%2BaDx%2FwlzjdFTfVMWstg1ay5AkpiNdrLoSXEZdFfw1IpXiyJCVLNW0yn&id=Project%3AHttp+Server+Example) and ['Tasker HTTP API' Tasker Project](https://taskernet.com/shares/?user=AS35m8l2%2FwhEId3sxz1jQWC8bgdrFTfNum%2BukXm6kwMk%2F4aLMYkmj8YbXhSTAjxapw%3D%3D&id=Project%3ATasker+HTTP+API) must both be installed and active on the Android device, with the server running. Remember to run the "Update GD HTTP Info" Task and (first time only) enter your Google Drive ID when prompted.
  - NOTE: MapTasker has the option to install 'Http Server Example' for you.  You can find this option under the 'GET XML FROM ANDROID DEVICE' panel.  But you *must* have 'Tasker HTTP API' pre-installed for this to work.
- Once retrieved, the XML is saved on your desktop and doesn't need constant re-fetching unless changed.
- Various other MapTasker features will first prompt you on your Android device for authorization to run the specific feature.


### 3
**AI Support**

Ai analysis is available through the GUI only. You can run an analysis using a single Project, Profile, Task, or Scene only. Support is available for server-based OpenAi (ChatGPT), Gemini, and Anthropic, as well as local-based Llama models.

Llama based models are supported via [Ollama](https://ollama.com/), which you must manually download, install and run it once to set up the server on your desktop.  MapTasker will dynamically load the Llama models for you if not already loaded.

The supporting AI libraries (OpenAI, Anthropic, Google and Ollama) are not installed with MapTasker, and MapTasker never installs them for you.  If you want AI analysis, install MapTasker with the `ai` extra (`pip install "maptasker[ai]"`, or `uv add "maptasker[ai]"`).  If you run an analysis without the library it needs, MapTasker shows an alert naming the missing package and the command to install it.  In this way, if you do not plan to use AI, then you do not incur the overhead.


## Application Editing and Analysis Caveats
**MapTasker Editing and Analysis Caveats**

Refer to the [Caveats](https://github.com/mctinker/Map-Tasker/blob/Master/caveats.md) document for details.


## Planned (in no particular order)

- [ ] Personal snippet library: save reusable action sequences, Tasks and Profile templates and insert them with parameters

- [ ] Plain-English explanations in the Map: an AI-written, cached and editable one-line summary of each Profile and Task

- [ ] Documentation site export: a linked set of Markdown or HTML pages, one per Project, Profile, Task and Scene, with call diagrams

- [ ] Three-way merge to merge two divergent backups

- [ ] Data Flow Audit: follows sensitive values

- [ ] Pull Secrets Into Variables: provide a more secure method for handling sensitive data


## Privacy Statement

No information whatsoever is captured and sent via the network to myself or any other third party, other than that listed below (Network Traffic).

Your AI API keys are kept in your operating system's keychain (Keychain on macOS, Credential Manager on Windows, the Secret Service on Linux).  Only a machine with no keychain gets a file instead, in your own configuration folder and readable by you alone.

When reporting an error, you will most likely be asked to provide the output log file from the error and your XML file, both of which will be solely used to debug the program and then immediately deleted.

Network traffic is as follows:

- Local LAN traffic when fetching XML directly from your Android device.
- On startup once a day, check against pypi.org to determine if a new release is available.
- Update the program from pypi.org (via `pip`) if 'Upgrade' is selected in the GUI.
- Read file 'Changelog.md' from '<https://github.com/mctinker/Map-Tasker>' if "What's New" is selected in the GUI.
- Ask 'taskernet.com' about a shared Project, Profile or Task when you check TaskerNet for updates.  The request carries the share's address and MapTasker's name and version, and nothing from your configuration.
- Ask 'ipinfo.io' for your time zone when an AI analysis is saved, so the file can be dated.  ipinfo.io sees your public IP address, as any web site you visit does.
- 'Report Issue' opens the GitHub Issues page in your browser.  'Copy Diagnostics' only puts a report on your clipboard, with paths, names and keys removed; nothing is sent, and you read it and paste it yourself.
- Control over LAN (MCP) talks only to your phone, on your local network.
- Use api.openai.com when using AI analysis with any of the OpenAi models.  The output of MapTasker is sent to the server via the standard API call for analysis.  Likewise for Claude (Anthropic), and Gemini (Google).
- New and updated local AI models will be loaded from '<https://ollama.com/library>' when running the AI Analysis feature.
- Image and video source hotlinks as defined via the '<img src=https://...>' HTML tag in Task action labels and TaskerNet descriptions will be accessed when clicked.  Examples: imgur.com, Youtube, Dropbox, Google Drive, etc.

## Contributing

Contributions are welcome! Here are some ways you can contribute to MapTasker:

**Reporting Bugs:**

- If you find a bug, please open an issue on the [GitHub Issues page](https://github.com/mctinker/Map-Tasker/issues).
- Include as much detail as possible:
  - Steps to reproduce the bug.
  - Expected behavior and actual behavior.
  - Your operating system and Python version.
  - MapTasker version.
  - Relevant parts of your Tasker XML file (if applicable, and ensure no sensitive information is included).
  - The `maptasker.log` file if generated with the `-debug` option.

**Suggesting Enhancements:**

- Open an issue on GitHub, outlining your suggestion.
- Explain the use case and why this enhancement would be beneficial.

**Pull Requests:**

- If you'd like to contribute code:
    1. Fork the repository.
    2. Create a new branch for your feature or bug fix (e.g., `feature/new-output-format` or `fix/xml-parsing-error`).
    3. Make your changes.
    4. Ensure your code adheres to the Ruff code style (as indicated by the badge).
    5. Add tests for your changes in the `tests/` directory if applicable.
    6. Ensure all tests pass.
    7. Submit a pull request to the `Master` branch.

**Coding Style:**

- This project uses [Ruff](https://docs.astral.sh/ruff/formatter/) for code formatting. Please ensure your contributions are formatted with Ruff.

We appreciate your help in making MapTasker better!

## Acknowledgements

[Taskometer](https://github.com/Taskomater/Tasker-XML-Info)

[©Connor Talbot 2021 for Clippy](https://github.com/con-dog/clippy)

[Ollama](https://ollama.com/), [OpenAi](https://openai.com/), [Claude AI](https://claude.ai), [Gemini AI](https://gemini.google.com/)

[NiceGui](https://nicegui.io/)

[!["Buy Me A Coffee"](./documentation_images/coffee.png)](https://www.buymeacoffee.com/mctinker)
