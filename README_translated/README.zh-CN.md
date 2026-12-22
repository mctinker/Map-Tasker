<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="../documentation_images/maptasker_logo_dark.png">
    <img src="../documentation_images/maptasker_logo_light.png" alt="MapTasker">
  </picture>
</p>

<div align="center">

![PyPI](https://img.shields.io/pypi/v/maptasker)
![PyPI - 下载](https://img.shields.io/pypi/dm/maptasker?color=green&label=downloads)
![下载](https://static.pepy.tech/personalized-badge/maptasker?period=total&units=international_system&left_color=grey&right_color=green&left_text=downloads)
![Python](https://img.shields.io/python/required-version-toml?tomlFilePath=https%3A%2F%2Fraw.githubusercontent.com%2Fmctinker%2FMap-Tasker%2Frefs%2Fheads%2FMaster%2Fpyproject.toml)
![PyPI - 许可证](https://img.shields.io/pypi/l/maptasker)
![](https://tokei.rs/b1/github/mctinker/Map-Tasker)
[![Sourcery](https://img.shields.io/badge/Sourcery-enabled-brightgreen)](https://sourcery.ai)
[![代码风格：ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)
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

> 本翻译由机器翻译生成，如有出入，请以 [英文原版 README](../README.md) 为准。

在您的桌面浏览器（macOS、Windows 11 或 Linux）中，查看、编辑和分析您的 Tasker 项目、配置、任务和场景。数据来源为 Tasker 的备份文件或导出的 XML 文件。

配置地图（Configuration Map）...
![MapTasker 配置地图：以彩色缩进大纲形式展示的一个 Project、其 Profile 和 Task，每个 Task 下列出其编号的 Action 及设置](../documentation_images/intro.png)

图表地图（Diagram Map）...
![MapTasker 图表地图：以方框绘制的 Project 和 Profile，其下方是 Task，连线表示哪个 Task 调用哪个 Task，其中一条调用路径被高亮显示](../documentation_images/Introd.png)

[[更多示例]](<https://github.com/mctinker/Map-Tasker/wiki#sample-output>)

这是一个配合 [Tasker](https://tasker.joaoapps.com/) 使用的应用程序，旨在运行于网页浏览器中（参见[注 1](#1)）。

我发现自己的 Tasker Project/Profile/Task/Scene 变得越来越难以管理，而手机屏幕又太小，无法方便地浏览这些 Project、Profile、Task 和 Scene。于是我编写了一个 Python 程序，根据保存在本地桌面硬盘上的 Tasker 备份 XML 文件，在网页浏览器中生成整个配置的完整地图。

随着时间推移，我不断完善这个地图，加入了许多附加选项，包括编辑 Tasker 对象以及对 Tasker 配置进行深入分析的能力。

Tasker 的备份文件或其他 Tasker 导出的 XML 文件，既可以手动上传到您的 PC/Mac/Linux 电脑或云盘，也可以由本程序直接从您的 Android 设备获取（参见[注 2](#2)）。

## 功能特性

### 查看您的配置

- 您可以选择输出信息的详细程度，从概要概览到非常详细的配置信息。
- 仅显示单个项目、配置、任务或场景……或者显示整个 XML 配置文件。
- 包含/排除“配置文件”和“任务”中的条件：状态、事件等。
- 您可以选择直接输出所有内容，或者通过对齐所有字段来使输出结果更整洁美观。
- 显示您的整个 Tasker 配置图，以及任务流程图。
- 更改外观：选择“浅色”或“深色”模式，选择您喜欢的字体，以及输出界面的各种部分的颜色。
- 通过将项目、配置和任务名称设置为斜体、粗体、高亮或带下划线，来突出显示它们。
- 包含 TaskerNet 描述和/或 Tasker 首选项。
- 对于复杂的配置，您可以选择性地包含一个快捷链接字典，指向您的项目、配置、任务和场景。
- 增强的搜索功能和结构化的“查找/替换”功能。
- 为您的项目、配置、任务和场景添加备注和标签。
- 根据特定条件（状态或事件）来确定“触发时机”。

### 编辑并修改

- 添加和编辑项目、配置、任务和场景。
- 从另一个 XML 文件导入 Tasker 对象，并导入其所有依赖项。
- 将旧版场景转换为“场景 V2”草稿。
- 管理全局变量：查看每个变量的设置和读取位置，在所有地方重命名变量，更改其值，并将其发送到您的手机。
- 将用户界面中显示的所有文本（例如：Flash、Notify、Say、对话框、场景标签）提取出来，以表格形式呈现，以便翻译或编辑，并将编辑后的文本重新应用。
- 应用命名和结构规则，并将大型项目拆分为较小的项目。
- 项目依赖关系：查看哪些项目使用了其他项目中的任务、场景和全局变量，以及哪些项目只能一起拆分。

### 分析并检查

- 分析 Tasker XML 文件的完整性，以及配置中使用的所有变量。
- 识别包含过多“操作”的任务，并建议将其拆分为多个任务；同时，查找彼此非常相似的任务。
- 兼容性检查：查看您的配置中使用的动作、事件和状态是否来自较新版本的 Tasker，以及它们在哪些地方被使用。
- 缺少资源：查找您的任务所引用的文件、文件夹、图像、声音、场景和应用程序，这些资源当前不在您的手机上。
- 记录 Task 使用的所有外部资源，以及从外部接收的数据。
- 插件淘汰助手：查找您正在使用的插件，以及 Tasker 现在可以自行完成的功能，并显示 Tasker 的内置功能如何替代每个插件，以及插件的使用位置。
- 新手机设置清单：列出在新手机上需要安装、授权、输入和启用的一切内容，并与您已设置的手机进行比对，同时保存您的进度。
- AI 分析选项，用于分析特定的项目、配置文件、任务或场景，可选择使用基于服务器的 ChatGPT/Claude/Gemini 或基于本地的 Llama（通过 Ollama）支持的模型。
- 将 XML 文件与已加载的 XML 文件进行比较，列出特定日期以来的更改，并进行趋势分析，以查看您的代码是否有所改进（或未改进）。
- 逐行分析 Task 的逻辑，并比较不同运行之间的差异。
- 找出导致电池耗电的原因。

### 与您的 Android 设备配合使用

- 使用导出的 XML 文件，或直接从您的 Android 设备获取 XML 文件，进行配置映射。
- 将项目、配置文件、任务和场景发送回您 Android 设备上的 Tasker。
- 在 Android 设备上运行实时监控，查看哪些配置文件和任务被触发。
- 检查 TaskerNet，查找“项目”、“配置文件”和“任务”的更新，如有可用更新，则应用。
- 如果您的手机上安装了 Tasker 6.8.1 beta 或更高版本，请将此电脑与手机配对，以便通过局域网（LAN）使用 Tasker 的远程控制功能（MCP），并从一个控制台运行其工具，该控制台会在执行任何可能更改手机设置的操作之前提示您。

### 按您喜欢的方式运行

- 命令行或图形用户界面。健康检查、比较、自上次更改、趋势和导出功能也可以在无窗口模式下运行，用于每日夜间检查（请参阅[通过命令行生成报告](#reports-from-the-command-line)）。
- 保存并恢复运行时设置。
- 自动检测更新，并可选择安装新版本。
- 复制诊断信息，在“报告问题”中，可以将版本、系统和最近出现的问题复制到剪贴板中，同时删除路径、名称和密钥等信息，以便提交包含必要信息的错误报告，从而帮助我们找到问题原因。

## 程序依赖

### - Python 3.11 或更高版本

### - Tasker 完整或部分 XML 文件：backup.xml 或其他 Tasker 导出的 XML 文件

&nbsp;&nbsp;&nbsp;系统会提示您在桌面上定位并选择由 Tasker 5 或 6 版本创建的、已导出的 XML 文件（例如 backup.xml）。您也可以选择直接从您的 Android 设备获取该文件（参见[注 2](#2)）。

### - AI 分析

&nbsp;&nbsp;&nbsp;如果使用基于服务器的分析，则需要有效的 API 密钥；如需进行本地分析，则需要安装 Ollama（参见[注 3](#3)）。

## 安装

本程序及其所有依赖项将占用约 230MB 的空间。建议将其安装在虚拟环境中（选项 2）。

| | pip| uv |
|---|---|---|
| 安装| `python -m pip install maptasker -U` | `uv add maptasker` |
| 使用 AI 分析功能安装| `python -m pip install "maptasker[ai]" -U` | `uv add "maptasker[ai]"` |
| 运行| `maptasker` | `uv run maptasker` |

AI 分析功能需要额外的库（OpenAI、Anthropic、Google 和 Ollama）。MapTasker 不会自动安装这些库；如果您需要它们，请按照第二行所示，安装带有 `ai` 扩展的 MapTasker。

### 安装到虚拟环境中

`xxx` 是您希望设置虚拟环境的目录。

2- 要将其安装到虚拟环境中，请在终端/命令提示符中输入以下命令：

```
cd xxx
python -m venv venv
source venv/bin/activate          # macOS/Linux
venv\Scripts\activate             # Windows
pip install maptasker
```

  ...或者...

```
cd xxx
uv venv
source .venv/bin/activate         # macOS/Linux
.venv\Scripts\activate            # Windows
uv pip install maptasker
```

## 使用方法

### 快速入门

1. 运行 `maptasker`（或 `uv run maptasker`）。一个浏览器标签将在 MapTasker 窗口中打开，地址为 `http://127.0.0.1:8080`，或者如果 8080 端口已被占用，则使用下一个可用的端口。
2. 加载配置文件，请在右侧面板的“**执行**”部分操作：
   - **选择本地 XML 文件**：从本计算机中选择一个 Tasker 备份文件或导出的 XML 文件。
   - **加载示例配置**：这是一个示例备份，您可以用来浏览和熟悉程序，如果您没有自己的配置，可以使用它。
   - **从 Android 设备获取 XML 文件**：从您的手机中获取（请参阅[注释 2](#2)）。
3. 在“显示视图”下，点击“地图”、“图表”或“树状图”。左侧的选项（详细程度、条件、名称、字体）会影响显示的样式。
4. 在右侧面板顶部的输入框中输入“**查找命令...**”，即可查找其他工具，例如“健康检查”、“兼容性检查”或“缺失资源”。

### 命令行报告<a id="reports-from-the-command-line"></a>

Health Check（健康检查）、Compare（比较）、Changes Since（变更追踪）、Export（导出）以及文件夹监视（watch）均可在无窗口模式下运行，因此可以自动检查每晚的 Tasker 备份（通过 `cron`、任务计划程序、`launchd` 或 CI 作业触发）：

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

- **`-file`** 会进行备份，或者使用一个文件夹（其中最新的 `.xml` 文件会被使用）。**`-outdir`** 用于选择文件保存的位置，而 **`-save`** 也会将报告保存为文件，就像窗口一样。
- 报告（以及所有报告内容）将输出到标准输出；所有其他内容都将输出到标准错误，因此 `maptasker -healthcheck -file backup.xml > report.txt` 产生的是一份简洁的报告。

- **历史记录。** 加载的备份会被记录在配置历史中，`-changes_since` 将读取该历史记录。
  - `-watch FOLDER` 会记录 `FOLDER` 中出现的每个新的、完整的备份，并按照文件日期进行记录，因此即使您没有打开 MapTasker，历史记录也会不断增加。
  - `-watch FOLDER -once` 仅执行一次，用于计划任务。
  - 历史记录保存在 MapTasker 运行目录下的一个名为 `MapTasker_Timeline` 的文件夹中，因此计划任务应使用 `-history_dir` 指向与窗口相同的文件夹。

- **其他设置不会受到影响。** 这些运行操作不会打开浏览器，也不会重写窗口中保存的设置。

- **退出代码**允许脚本根据结果执行操作：

  | 代码 | 含义 |
  |---|---|
  | 0 | 已完成，且无需报告任何内容 |
  | 10 | 报告发现了问题：Health Check 错误（使用 `-fail_on warning` 以包含警告，使用 `-fail_on never` 以忽略警告），或存在差异 |
  | 11 | `-changes_since` 没有可供比较的更早配置（首次运行将开始建立历史记录） |
  | 1 | 程序错误 |
  | 2 | 无法写入文件（包括无法使用的 `-outdir` 文件夹），或无法生成输出 |
  | 3 | 该文件不是有效的 Tasker 备份 |
  | 5 | 未找到请求的单个 Project、Profile 或 Task（通过 `-project`、`-profile` 或 `-task` 指定） |
  | 6 | 未提供文件，或该文件/文件夹不存在 |
  | 7 | 选项无效，例如颜色设置错误、未知的 `-fail_on` 值，或将某个文件与其自身进行比较 |
  | 8 | 对运行 Tasker 服务器的 Android 设备的请求失败 |

## 程序输出

MapTasker 会在桌面和 Android 设备上生成多种输出文件。

有关 MapTasker 生成的输出的完整列表，请参阅[维基百科（wiki）](https://github.com/mctinker/Map-Tasker/wiki/Generated-Output)。

## 更多：[[运行时选项]](https://github.com/mctinker/Map-Tasker/wiki/Runtime-Options)&nbsp;&nbsp;&nbsp;[[示例输出]](https://github.com/mctinker/Map-Tasker/wiki#sample-output)

## 项目结构

以下是主要文件及其用途的简要概述：

- `maptasker/`：包含核心应用程序代码。
  - `maptasker/src/`：MapTasker 的主要 Python 源代码文件，按层级组织在子包中
    (每一层只能导入其下方层级的内容；`lint-imports` 强制执行此规则)：
    - `gui/`：NiceGUI 的窗口、对话框及其事件处理程序。
    - `device/`：MapTasker 在 Android 设备上的功能，是通过 Tasker 的 HTTP 服务器实现的。
    - `mapops/`：批量替换、重构、修复、恢复和编写；以及 TaskerNet 和相关工具。
    - `analysis/`：配置中提出的只读问题。
    - `mapgen/` 和 `edit/`：从备份中加载地图，并使用地图、任务、配置文件、项目和场景编辑器来构建地图。
    - `core/`：运行状态，Tasker的动作表和共享实用工具。
    - `mapit.py`、`progargs.py`、`runcli.py`、`rungui.py`、`clireports.py`：入口点。
  - `maptasker/assets/`：应用程序使用的静态资源，例如图标、图片和 JSON 数据。
  - `maptasker/locale`：用于翻译的语言文件。
- `documentation_images/`：本 README 文件及其他文档中使用的图片。
- `tools/`：开发过程中使用的工具。
- `tests/`：包含用于确保代码质量的测试脚本和相关文件。
- `maptasker/main.py`：这是在执行 `maptasker` 命令之后的入口。 从克隆的仓库中运行 `python -m maptasker.main`。
- `LICENSE`：该项目的 MIT 许可证文件。
- `README.md`：这个文件。
- `Changelog.md`：记录每个版本的修改内容。
- `pyproject.toml`：项目元数据和构建系统配置。

## 许可证

本项目基于 [MIT 许可证](../LICENSE) 授权。

MIT 许可证是起源于麻省理工学院（MIT）的一种宽松的自由软件许可证。作为一种宽松许可证，它对再利用的限制非常有限，因此具有很高的许可证兼容性。

简而言之，这意味着您可以自由地：

- **使用**：出于任何目的（商业或私人用途）使用本软件。
- **修改**：修改本软件。
- **分发**：分发原始或修改后的软件。
- **再授权**：对软件进行再授权。

您必须：

- **包含版权声明**：在软件的任何重要部分中包含原始版权声明及许可证本身。

本软件按"现状"提供，不附带任何形式的担保。完整许可证文本请参阅 [LICENSE](../LICENSE) 文件。

## 故障排除与常见问题（FAQ）

**问：在 Windows 的记事本（Notepad）中，`MapTasker_Map.txt` 图表看起来排列错乱。**

答：记事本可能无法正确处理此文件的间距。

建议使用其他文本编辑器，例如 Notepad++、VS Code 或 Typepad（并将其设置为 `.txt` 文件的默认程序）。请确保关闭"自动换行"并使用等宽字体。

**问：如何直接从我的 Android 设备获取 Tasker XML 文件？**

答：前提条件：

1 - 浏览器所在的电脑与 Android 设备需处于同一局域网内。

2- 以下两个示例 Tasker 项目位于您的目标 Android 设备上，并且必须已安装，且所有配置文件已启用：

  ['Http Server Example' Tasker 项目](https://taskernet.com/shares/?user=AS35m8ne7oO4s%2BaDx%2FwlzjdFTfVMWstg1ay5AkpiNdrLoSXEZdFfw1IpXiyJCVLNW0yn&id=Project%3AHttp+Server+Example)  
  ['Tasker HTTP API' Tasker 项目](https://taskernet.com/shares/?user=AS35m8l2%2FwhEId3sxz1jQWC8bgdrFTfNum%2BukXm6kwMk%2F4aLMYkmj8YbXhSTAjxapw%3D%3D&id=Project%3ATasker+HTTP+API)

更多详细信息请参阅本 README 文件的 [第 2 节](#2)。

**问：对于中文、韩语或日语的名称，图表连接线会出现错位。**

答：这是图表绘制库中与这些语言的字体度量相关的一个已知问题。

**问：为什么某些 Task 的 Action 和 Profile 的 State/Event 无法进行编辑/添加？

答：在某些情况下，这些 Action、Event 或 State 所需的信息仅能在 Android 设备和/或 Tasker 本身中获得。如果允许编辑这些内容，将导致 Task 或 Profile 不完整，从而造成 Tasker 运行失败。

## 注释

"故障排除与常见问题"部分中提及的部分要点的详细信息，保留于此供进一步参考。

### 1
**Windows 11 相关说明：**

- 仅支持 Windows 11。更早版本的 Windows 均不受支持。
- 若 `MapTasker_Map.txt` 在记事本中显示有问题，请使用其他文本编辑器（如 Typepad）并将其设置为 `.txt` 文件的默认程序。

### 2
**从 Android 直接获取 XML：**

要直接获取 Tasker XML 文件：

- 请确保桌面设备和 Android 设备连接到同一局域网，并且 Tasker 正在运行。
- 必须在 Android 设备上安装并启用[“Http Server Example” Tasker 项目](https://taskernet.com/shares/?user=AS35m8ne7oO4s%2BaDx%2FwlzjdFTfVMWstg1ay5AkpiNdrLoSXEZdFfw1IpXiyJCVLNW0yn&id=Project%3AHttp+Server+Example) 和[“Tasker HTTP API” Tasker 项目](https://taskernet.com/shares/?user=AS35m8l2%2FwhEId3sxz1jQWC8bgdrFTfNum%2BukXm6kwMk%2F4aLMYkmj8YbXhSTAjxapw%3D%3D&id=Project%3ATasker+HTTP+API)，并且服务器必须正在运行。请记得运行“更新 GD HTTP 信息”任务，并在首次运行时，根据提示输入您的 Google Drive ID。
  - 注意：MapTasker 具有安装“HTTP 服务器示例”的选项。您可以在“从 Android 设备获取 XML”面板中找到此选项。但要使此功能正常运行，您*必须*预先安装“Tasker HTTP API”。
- 获取后，XML 文件将保存到您的桌面，除非文件发生更改，否则无需重复获取。
- MapTasker 的其他各项功能在使用前，会首先在您的 Android 设备上提示您，请求授权以运行该功能。

### 3
**AI 支持**

AI 分析功能仅在图形界面中可用。您只能针对单个 Project、Profile、Task 或 Scene 运行分析。支持基于服务器的 OpenAi（ChatGPT）、Gemini 和 Anthropic，以及基于本地的 Llama 模型。

基于 Llama 的模型通过 [Ollama](https://ollama.com/) 提供支持，您需要手动下载、安装并至少运行一次，以在您的桌面上建立该服务器。如果尚未加载相应的 Llama 模型，MapTasker 会为您动态加载。

MapTasker 未包含支持的 AI 库（OpenAI、Anthropic、Google 和 Ollama），并且 MapTasker 也不会自动安装这些库。如果您需要 AI 分析功能，请安装带有 `ai` 附加组件（或 `pip install "maptasker[ai]"`、`uv add "maptasker[ai]"`）的 MapTasker。如果运行需要特定库但未安装该库的分析，MapTasker 会显示一个警告，告知缺少的软件包名称以及安装命令。 这样，如果您不打算使用 AI 功能，则可以避免不必要的开销。

## 应用程序编辑与分析注意事项
**MapTasker 编辑与分析注意事项**

详情请参阅[注意事项](https://github.com/mctinker/Map-Tasker/blob/Master/caveats.md)文档。

## 待办事项列表（排列不分先后）

- [x] 自动查找与任务内容高度相似的任务（例如，通过复制粘贴而创建，但存在细微差异），并提供合并功能。

- [x] Live Run Monitor（实时运行监视器）：实时流式展示手机上触发的 Profile 和 Task，并在图表视图中高亮显示它们

- [ ] 地图中的通俗解释：由 AI 撰写、经过缓存且可编辑的每个 Profile 和 Task 的一行摘要

- [ ] 文档站点导出：导出一组相互链接的 Markdown 或 HTML 页面，每个 Project、Profile、Task 和 Scene 各一页，并带有调用关系图

- [ ] 热力图：显示一段时间内的实时数据，可以帮助您了解哪些区域发生火灾。

- [ ] 查找与任务内容高度相似的任务，这些任务可能通过复制和粘贴进行修改，并提供合并功能。

## 隐私声明

除下文（网络流量）所列内容外，不会有任何信息通过网络被捕获并发送给本人或任何第三方。

您的 AI API 密钥存储在操作系统中（macOS 上的 Keychain，Windows 上的凭据管理器，Linux 上的 Secret Service）。只有在没有密钥链的机器上，才会将密钥存储在一个文件中，该文件位于您自己的配置文件夹中，并且只有您可以读取。

如果您报告了一个错误，您很可能会被要求提供错误发生时的输出日志文件以及您的 XML 文件，这两者仅用于调试本程序，使用后会立即删除。

网络流量情况如下：

- 从您的 Android 设备直接获取 XML 文件时，本地局域网流量。
- 每天启动时，检查 pypi.org 以确定是否有新版本可用。
- 如果用户界面中选择了“更新”，则从 pypi.org（通过 `pip`）更新程序。
- 如果在图形用户界面中选择了“更新内容”，则读取文件“Changelog.md”，该文件位于“<https://github.com/mctinker/Map-Tasker>”中。
- 在您检查 TaskerNet 是否有更新时，向 'taskernet.com' 询问有关共享项目、配置或任务的信息。请求包含共享地址以及 MapTasker 的名称和版本，不包含您配置中的任何内容。
- 在保存 AI 分析结果时，向 “ipinfo.io” 查询您的时区，以便为文件添加日期信息。 “ipinfo.io” 可以访问您的公共 IP 地址，就像任何您访问的网站一样。
- “报告问题”会在您的浏览器中打开 GitHub 问题的页面。“复制诊断信息”只会将报告复制到您的剪贴板中，并删除路径、名称和密钥等信息；不会发送任何内容，您需要自行阅读并粘贴。
- 通过局域网（MCP）进行控制，仅与您的手机在本地网络中进行通信。
- 在使用任何 OpenAI 模型进行 AI 分析时，请使用 api.openai.com。MapTasker 的输出会通过标准的 API 调用方式发送到服务器进行分析。同样适用于 Claude（Anthropic）和 Gemini（Google）。
- 在运行 AI 分析功能时，系统将从“<https://ollama.com/library>”加载新的和更新的本地 AI 模型。
- 当点击带有“<img src=https://...>”HTML标签的Tasker操作标签或TaskerNet描述中的图像和视频源热链接时，系统将访问这些链接。示例：imgur.com、YouTube、Dropbox、Google Drive等。

## 贡献指南

欢迎贡献！以下是您可以为 MapTasker 做出贡献的一些方式：

**报告错误：**

- 如果您发现任何问题，请在 [GitHub Issues 页面](https://github.com/mctinker/Map-Tasker/issues) 上提交一个问题。
- 尽可能详细地说明：
  - 重现该问题的步骤。
  - 预期行为与实际行为。
  - 您的操作系统和 Python 版本。
  - MapTasker 版本。
  - 与 Tasker XML 文件的相关部分（如果适用，并确保其中不包含任何敏感信息）。
  - 生成的 `maptasker.log` 文件（如果使用了 `-debug` 选项）。

**提出改进建议：**

- 在 GitHub 上提交一个 issue，说明您的建议。
- 解释该使用场景，以及为什么这项改进会有益。

**提交 Pull Request：**

- 如果您想贡献代码：
    1. Fork（派生）该仓库。
    2. 为您的功能或错误修复创建一个新分支（例如 `feature/new-output-format` 或 `fix/xml-parsing-error`）。
    3. 进行您的更改。
    4. 确保您的代码符合 Black 代码风格（如徽章所示）。
    5. 如适用，请在 `tests/` 目录中为您的更改添加测试。
    6. 确保所有测试均通过。
    7. 向 `Master` 分支提交 pull request。

**编码风格：**

- 本项目使用 [Ruff](https://docs.astral.sh/ruff/formatter/) 进行代码格式化。请确保您的贡献已使用 Ruff 进行格式化。

感谢您为改进 MapTasker 所提供的帮助！

## 已知问题

[Taskometer](https://github.com/Taskomater/Tasker-XML-Info)

[©Connor Talbot 2021，Clippy 作者](https://github.com/con-dog/clippy)

[Ollama](https://ollama.com/)、[OpenAi](https://openai.com/)、[Claude AI](https://claude.ai)、[Gemini AI](https://gemini.google.com/)

[NiceGui](https://nicegui.io/)

[!["Buy Me A Coffee"](../documentation_images/coffee.png)](https://www.buymeacoffee.com/mctinker)
