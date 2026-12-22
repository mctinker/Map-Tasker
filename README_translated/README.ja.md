<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="../documentation_images/maptasker_logo_dark.png">
    <img src="../documentation_images/maptasker_logo_light.png" alt="MapTasker">
  </picture>
</p>

<div align="center">

![PyPI](https://img.shields.io/pypi/v/maptasker)
![PyPI - ダウンロード数](https://img.shields.io/pypi/dm/maptasker?color=green&label=downloads)
![ダウンロード数](https://static.pepy.tech/personalized-badge/maptasker?period=total&units=international_system&left_color=grey&right_color=green&left_text=downloads)
![Python](https://img.shields.io/python/required-version-toml?tomlFilePath=https%3A%2F%2Fraw.githubusercontent.com%2Fmctinker%2FMap-Tasker%2Frefs%2Fheads%2FMaster%2Fpyproject.toml)
![PyPI - ライセンス](https://img.shields.io/pypi/l/maptasker)
![](https://tokei.rs/b1/github/mctinker/Map-Tasker)
[![Sourcery](https://img.shields.io/badge/Sourcery-enabled-brightgreen)](https://sourcery.ai)
[![コードスタイル: ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)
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

> この翻訳は自動的に生成されたものです。内容に相違がある場合は、[英語のオリジナル README](../README.md) が優先されます。

デスクトップブラウザ（macOS、Windows 11、またはLinux）で、TaskerのバックアップまたはエクスポートされたXMLファイルから、Taskerのプロジェクト、プロファイル、タスク、シーンを表示、編集、分析します。

コンフィギュレーションマップ（Configuration Map）...
![MapTasker のコンフィギュレーションマップ：1つの project とその profiles、tasks を色分けされたインデント付きのアウトラインで表示し、各 task の番号付き action とその設定が下に列記されている](../documentation_images/intro.png)

ダイアグラムマップ（Diagram Map）...
![MapTasker のダイアグラムマップ：project とその profiles が箱として描かれ、その下に tasks があり、どの task がどの task を呼び出すかを線で示し、1つの呼び出しパスが強調表示されている](../documentation_images/Introd.png)

[[その他のサンプル]](<https://github.com/mctinker/Map-Tasker/wiki#sample-output>)

これは [Tasker](https://tasker.joaoapps.com/) を補完するアプリケーションで、Web ブラウザ上で動作するように設計されています（[注1](#1) 参照）。

私は自分の Tasker の Project/Profile/Task/Scene が管理不能になりつつあり、電話の画面が小さすぎてそれらをナビゲートするのが難しいことに気づきました。そこで、ローカルのデスクトップドライブに保存した Tasker のバックアップ XML ファイルに基づき、Web ブラウザ内に設定全体の完全なマップを提供する Python プログラムを書きました。

その後、Tasker オブジェクトの編集や Tasker の設定の詳細な分析機能など、多くの追加オプションを加えてこのマップを改良してきました。

Tasker のバックアップ、または他の Tasker からエクスポートされた XML は、手動で PC/Mac/Linux/クラウドドライブにアップロードすることも、本プログラムが Android デバイスから直接取得することもできます（[注2](#2) 参照）。

## 機能

### 設定を確認する

- 出力の詳細レベルを選択してください。概要レベルから、設定の非常に詳細なレベルまで設定できます。
- プロジェクト、プロファイル、タスク、またはシーンのいずれか1つのみを表示するか、XML構成全体を表示します。
- プロファイルとタスクの条件（状態、イベントなど）を含める/除外する。
- すべての要素をそのまま出力するか、すべてのフィールドを揃えて見やすく整形するかを選択します。
- Tasker の構成全体とタスクフローを図で表示します。
- 表示設定を変更：表示モード（「ライト」または「ダーク」）、お好みのフォント、および出力の各部の色を選択してください。
- 「プロジェクト名」「プロファイル名」「タスク名」をイタリック体、太字、ハイライト、または下線で表示することで、見やすく強調します。
- TaskerNet の説明および/または Tasker の設定を含める。
- 複雑な設定の場合、プロジェクト、プロファイル、タスク、シーンへのホットリンクをまとめた辞書を必要に応じて含めることができます。
- 高度な検索と構造化された「検索/置換」機能。
- プロジェクト、プロファイル、タスク、シーンにメモとタグを追加します。
- 特定の条件（状態またはイベント）に基づいて、「何がトリガーとなるか」を決定します。

### 編集と変更

- プロジェクト、プロファイル、タスク、シーンの追加と編集。
- 別の XML ファイルから Tasker オブジェクトとそのすべての依存関係をインポートします。
- 従来のシーンを、シーン V2 のドラフトに変換します。
- グローバル変数を管理：各変数の設定・参照箇所を確認、一括して名前を変更、値を変更、そしてスマートフォンへ送信します。
- ユーザーが読むすべてのテキスト（Flash、Notify、Say、ダイアログ、シーンラベルなど）をテーブル形式で抽出し、翻訳または編集できるようにし、編集したテキストを元に戻します。
- 命名規則と構造規則を適用し、大規模なプロジェクトをより小さなプロジェクトに分割します。
- プロジェクト間の依存関係：他のプロジェクトで使用されているタスク、シーン、グローバル変数を確認し、まとめて分割する必要があるプロジェクトを特定します。

### 解析と確認

- Tasker XMLと、設定全体で使用されている多数の変数の健全性を分析します。
- アクションの数が多すぎるタスクを特定し、複数のタスクに分割すべきかどうかを判断し、また、ほぼ同じ内容のタスクを見つけ出します。
- 互換性チェック：設定で使用されているアクション、イベント、および状態のうち、ターゲットとしている Tasker のバージョンよりも新しい Tasker で導入されたものと、それらが使用されているすべての箇所を確認します。
- 参照ファイルが見つかりません：タスクで参照されているファイル、フォルダー、画像、サウンド、シーン、アプリのうち、お使いの携帯電話に存在しないものを探します。
- TaskがAndroidデバイスの外で使用するすべての要素と、外部から取り込むものをリストアップします。
- プラグイン廃止アドバイザー：Taskerで現在利用しているプラグインのうち、Taskerの機能で代替できるもの、代替する機能、およびプラグインの使用箇所を特定します。
- 新スマホ設定チェックリスト：インストール、許可、入力、有効化すべき項目をすべてリストアップ。設定済みのスマホと比較し、進捗状況を保存します。
- AI分析オプション：特定のプロジェクト、プロファイル、タスク、またはシーンを、サーバーベースのChatGPT/Claude/Gemini、またはローカルベースのLlama（Ollama経由）のいずれかの対応モデルを使用して分析します。
- 読み込まれたXMLファイルとXMLファイルを比較し、特定の日以降の変更点をリスト表示し、コードが改善されているかどうか（またはそうでないか）を分析します。
- タスクの処理手順をステップごとに確認し、異なる実行結果を比較します。
- バッテリー消費が大きい箇所を特定します。

### Androidデバイスと連携

- エクスポートされたXMLファイルを使用するか、Androidデバイスから直接XMLファイルを読み込んで、設定のマッピングを行います。
- プロジェクト、プロファイル、タスク、シーンをAndroidデバイス上のTaskerに送信します。
- Android デバイスでライブモニタを起動し、どのプロファイルとタスクが実行されるかを確認します。
- TaskerNet で、プロジェクト、プロファイル、タスクの更新を確認し、利用可能な場合は適用します。
- Tasker 6.8.1ベータ版以降をご利用の場合、このコンピューターとスマートフォンをペアリングして、TaskerのLAN経由の制御（MCP）を使用し、スマートフォンの設定を変更する可能性のある操作を行う前に確認を求めるコンソールからツールを実行できます。

### 好きなように実行

- コマンドラインまたは GUI で利用できます。Health Check、Compare、Changes Since、Trend、Export はウィンドウを開かずに実行することもでき、毎晩のチェックに使えます（[コマンドラインからのレポート](#reports-from-the-command-line)を参照）。
- 実行時の設定を保存および復元します。
- 新しいバージョンの自動検出と、必要に応じてインストールを行います。
- 「問題を報告」の下にある「診断情報をコピー」をクリックすると、バージョン、システム情報、最近発生した問題などが、パス、ファイル名、キーなどの情報が削除された状態でクリップボードにコピーされます。これにより、問題の原因を特定するために必要な情報がすべて含まれた状態でバグ報告を送信できます。

## プログラムの依存関係

### - Python バージョン 3.11 以上

### - Tasker の完全または部分 XML ファイル：backup.xml、またはその他の Tasker からエクスポートされた XML ファイル

&nbsp;&nbsp;&nbsp;Tasker のバージョン 5 またはバージョン 6 で作成された、デスクトップ上の Tasker からエクスポートされた XML ファイル（例：backup.xml）を探して指定するように求められます。任意で、Android デバイスから直接取得することもできます（[注2](#2) 参照）。

### - AI 分析

&nbsp;&nbsp;&nbsp;サーバーベースの分析を使用する場合は有効な API キーが必要であり、ローカル分析には Ollama のインストールが必要です（[注3](#3) 参照）。

## インストール

このプログラムとそのすべての前提条件は、約 230MB の容量を必要とします。仮想環境へのインストールをお勧めします（オプション2）。

| | pip| uv |
|---|---|---|
| インストール| `python -m pip install maptasker -U` | `uv add maptasker` |
| AI分析によるインストール| `python -m pip install "maptasker[ai]" -U` | `uv add "maptasker[ai]"` |
| 実行| `maptasker` | `uv run maptasker` |

AI解析機能を使用するには、追加のライブラリ（OpenAI、Anthropic、Google、Ollama）が必要です。MapTaskerはこれらのライブラリを自動的にインストールしません。使用する場合は、2行目の例のように、`ai`の追加オプションを指定してMapTaskerをインストールしてください。

### 仮想環境へのインストール

`xxx` は、仮想環境をセットアップしたいディレクトリです。

2- 仮想環境にインストールするには、ターミナル/コマンドプロンプトで次のコマンドを入力してください:

```
cd xxx
python -m venv venv
source venv/bin/activate          # macOS/Linux
venv\Scripts\activate             # Windows
pip install maptasker
```

  ...または...

```
cd xxx
uv venv
source .venv/bin/activate         # macOS/Linux
.venv\Scripts\activate            # Windows
uv pip install maptasker
```

## 使用方法

### クイックスタート

1. `maptasker`（または`uv run maptasker`）を実行します。MapTaskerウィンドウにブラウザのタブが開きます。ポートは`http://127.0.0.1:8080`、または8080が使用中の場合は、次に利用可能なポートになります。
2. 右側のパネルの「実行」セクションで、設定を読み込みます。
   - **ローカルのXMLファイルを選択**: このコンピューターにあるTaskerのバックアップファイルまたはエクスポートされたXMLファイルを選択してください。
   - **デモ設定を読み込む**: 実際に使用できる設定がない場合に、試用目的で利用できるバックアップです。
   - **Android デバイスから XML を取得**: 携帯電話から取得します（[注記 2](#2) を参照）。
3. 「表示」セクションで「マップ」「図」「ツリー」をクリックします。左側のオプション（詳細レベル、条件、名前、フォント）によって、表示内容が決まります。
4. 右側のパネルの上部にある「**コマンドを検索...**」と入力すると、ヘルスチェック、互換性チェック、または不足しているリソースなどの他のツールを検索できます。

### コマンドラインからのレポート<a id="reports-from-the-command-line"></a>

Health Check、Compare、Changes Since、Export、およびフォルダの監視（watch）はウィンドウなしで実行されるため、毎晩の Tasker バックアップを自動的にチェックできます（`cron`、タスクスケジューラ、`launchd`、または CI ジョブから）：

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

- **`-file`** はバックアップを作成するか、フォルダーを指定します（最も新しい `.xml` ファイルが使用されます）。**`-outdir`** でファイルの保存先を選択し、**`-save`** でもレポートをファイルとして保存します（ウィンドウと同様）。
- レポートは標準出力にのみ出力されます。それ以外のすべての出力は標準エラーに出力されるため、`maptasker -healthcheck -file backup.xml > report.txt`はクリーンなレポートを出力します。

- **履歴。** 読み込まれたバックアップは、設定履歴に記録されます。`-changes_since`はこの履歴を参照します。
  - `-watch FOLDER`は、`FOLDER`に保存された最新の完全バックアップを、ファイルの日付とともに記録します。そのため、MapTaskerを開かない日でも、バックアップ履歴が蓄積されていきます。
  - `-watch FOLDER -once` は、スケジュールされたジョブに対して1回だけ実行されます。
  - 履歴は、MapTaskerが起動されているディレクトリ内の`MapTasker_Timeline`という名前のフォルダーに保存されます。そのため、スケジュールされたジョブでは、ウィンドウで使用されているものと同じフォルダーを指すように、`-history_dir`を使用する必要があります。

- **その他の設定は変更されません。** これらの実行処理では、ブラウザは開かれず、ウィンドウに保存されている設定も書き換えられません。

- **終了コード** を使用すると、スクリプトで結果に基づいて処理を実行できます。

  | コード | 意味 |
  |---|---|
  | 0 | 完了し、報告すべき内容は何もなかった |
  | 10 | レポートが何かを検出した：Health Check のエラー（警告を含めるには `-fail_on warning`、無視するには `-fail_on never`）、または差分 |
  | 11 | `-changes_since` に比較対象の以前の設定がなかった（最初の実行で履歴が始まる） |
  | 1 | プログラムエラー |
  | 2 | ファイルを書き込めなかった（使用できない `-outdir` フォルダを含む）、または出力を作成できなかった |
  | 3 | ファイルが有効な Tasker バックアップではない |
  | 5 | 要求された単一の Project、Profile、または Task（`-project`、`-profile`、または `-task`）が見つからなかった |
  | 6 | ファイルが指定されなかった、またはファイル／フォルダが存在しない |
  | 7 | 無効なオプション、例えば不正な色、未知の `-fail_on` 値、またはファイルを自分自身と比較した場合 |
  | 8 | Tasker サーバーを実行している Android デバイスへのリクエストが失敗した |

## プログラムの出力

MapTasker はデスクトップと Android デバイスの両方に複数の出力ファイルを生成します。

MapTasker が生成する出力の完全なリストについては、[wiki](https://github.com/mctinker/Map-Tasker/wiki/Generated-Output) を参照してください。

## 詳細：[[実行オプション]](https://github.com/mctinker/Map-Tasker/wiki/Runtime-Options)&nbsp;&nbsp;&nbsp;[[サンプル出力]](https://github.com/mctinker/Map-Tasker/wiki#sample-output)

## プロジェクト構成

主なファイルとその目的の概要です：

- `maptasker/`: 実際のアプリケーションコードが含まれています。
  - `maptasker/src/`: MapTaskerのロジックに関する主要なPythonソースファイル。レイヤーごとにサブパッケージで整理されています。
    （あるレイヤーは、その下にあるレイヤーから必要なものだけをインポートできます。`lint-imports`はそのルールを強制します。）
    - `gui/`: NiceGUI のウィンドウ、ダイアログ、およびそれらのイベントハンドラ。
    - `device/`: Tasker の HTTP サーバーを通じて、Android デバイス上で TaskTasker が行う処理。
    - `mapops/`: 大量置換、リファクタリング、修理、復元、およびドラフト作成; TaskerNet および関連ツール。
    - `analysis/`: 設定に対して、読み取り専用で質問された項目。
    - `mapgen/` と `edit/`: バックアップの読み込みと、それに基づいてマップの作成、およびタスク、プロファイル、プロジェクト、シーンエディターの使用。
    - `core/`: 実行状態、Taskerのアクションテーブル、および共有ユーティリティ。
    - `mapit.py`、`progargs.py`、`runcli.py`、`rungui.py`、`clireports.py`：開始地点
  - `maptasker/assets/`: アプリケーションで使用されるアイコン、画像、JSONデータなどの静的アセット。
  - `maptasker/locale`: 翻訳用の言語ファイル。
- `documentation_images/`: このREADMEおよびその他のドキュメントで使用されている画像。
- `tools/`: 開発時に使用されたツール。
- `tests/`: コードの品質を保証するためのテストスクリプトおよび関連ファイルが含まれています。
- `maptasker/main.py`: `maptasker`コマンドの背後にあるエントリポイント。クローンされたリポジトリから、`python -m maptasker.main`を実行します。
- `LICENSE`: プロジェクトのライセンスファイル。
- `README.md`: このファイル。
- `Changelog.md`：各バージョンで実施された変更の記録。
- `pyproject.toml`: プロジェクトのメタデータおよびビルドシステムの構成。

## ライセンス

このプロジェクトは [MIT ライセンス](../LICENSE) の下でライセンスされています。

MIT ライセンスは、マサチューセッツ工科大学（MIT）で生まれた許容的（permissive）なフリーソフトウェアライセンスです。許容的ライセンスであるため、再利用に対する制限が非常に限られており、したがって高いライセンス互換性を持っています。

簡単に言えば、これは以下を自由に行えることを意味します：

- **使用**：ソフトウェアを商用・私的を問わずあらゆる目的で使用すること。
- **変更**：ソフトウェアを変更すること。
- **配布**：オリジナルまたは変更したソフトウェアを配布すること。
- **サブライセンス**：ソフトウェアをサブライセンスすること。

以下を行う必要があります：

- **著作権の記載**：ソフトウェアの実質的な部分に、オリジナルの著作権表示とライセンス自体を含めること。

ソフトウェアは、いかなる種類の保証もなく「現状のまま（AS IS）」提供されます。ライセンスの全文については、[LICENSE](../LICENSE) ファイルを参照してください。

## トラブルシューティングと FAQ

**Q：Windows のメモ帳（Notepad）で `MapTasker_Map.txt` のダイアグラムが崩れて表示されます。**

A：メモ帳はこのファイルの間隔を正しく処理できない場合があります。

Notepad++、VS Code、Typepad などの別のテキストエディタを使用することをお勧めします（そして `.txt` ファイルの既定のエディタに設定してください）。「テキストの折り返し」が無効になっており、等幅フォントが使用されていることを確認してください。

**Q：Android デバイスから直接 Tasker XML ファイルを取得するにはどうすればよいですか？**

A：前提条件：

1－ ブラウザと Android デバイスが同じローカルネットワーク上にある必要があります。

2- ターゲットとなるAndroidデバイスにインストールされている、以下の2つのサンプルTaskerプロジェクト。どちらも、すべてのプロファイルが有効になっている状態でインストールされている必要があります。

  [「Http Server Example」Taskerプロジェクト](https://taskernet.com/shares/?user=AS35m8ne7oO4s%2BaDx%2FwlzjdFTfVMWstg1ay5AkpiNdrLoSXEZdFfw1IpXiyJCVLNW0yn&id=Project%3AHttp+Server+Example)  
  [「Tasker HTTP API」Taskerプロジェクト](https://taskernet.com/shares/?user=AS35m8l2%2FwhEId3sxz1jQWC8bgdrFTfNum%2BukXm6kwMk%2F4aLMYkmj8YbXhSTAjxapw%3D%3D&id=Project%3ATasker+HTTP+API)

詳細については、このREADMEの[注記2](#2)をご参照ください。

**Q：中国語、韓国語、または日本語の名前で、ダイアグラムのコネクタの位置がずれます。**

A：これはダイアグラム描画ライブラリにおける、これらの言語のフォントメトリクスに関連する既知の問題です。

**Q：一部の Task の action や Profile の state/event が編集／追加できないのはなぜですか？

A：場合によっては、これらの action、event、または state には、Android および／または Tasker 自体でのみ利用可能な情報が必要です。これらの編集を許可すると、不完全な Task または Profile になり、Tasker の障害を引き起こす可能性があります。

## 注記

「トラブルシューティングと FAQ」セクションで触れられたいくつかのポイントの詳細を、追加の文脈のためにここに残しています。

### 1
**Windows 11 固有の情報：**

- Windows 11 のみがサポートされています。それ以前の Windows バージョンはサポートされていません。
- メモ帳で `MapTasker_Map.txt` の表示に問題がある場合は、Typepad などの別のテキストエディタを使用し、`.txt` ファイルの既定に設定してください。

### 2
**Android からの XML の直接取得：**

Tasker の XML ファイルを直接取得するには：

- デスクトップとAndroidデバイスの両方が同じローカルネットワークに接続されており、Taskerが実行されていることを確認してください。
- Android デバイスに、[「Http Server Example」Tasker プロジェクト](https://taskernet.com/shares/?user=AS35m8ne7oO4s%2BaDx%2FwlzjdFTfVMWstg1ay5AkpiNdrLoSXEZdFfw1IpXiyJCVLNW0yn&id=Project%3AHttp+Server+Example) と[「Tasker HTTP API」Tasker プロジェクト](https://taskernet.com/shares/?user=AS35m8l2%2FwhEId3sxz1jQWC8bgdrFTfNum%2BukXm6kwMk%2F4aLMYkmj8YbXhSTAjxapw%3D%3D&id=Project%3ATasker+HTTP+API) の両方をインストールし、有効にして、サーバーを起動する必要があります。忘れずに「GD HTTP 情報の更新」タスクを実行し、（初回のみ）プロンプトが表示されたら Google ドライブ ID を入力してください。
  - 注意：MapTaskerには、「Http Server Example」をインストールするオプションがあります。このオプションは、「ANDROIDデバイスからXMLを取得」パネルにあります。ただし、この機能を使用するには、事前に「Tasker HTTP API」をインストールしておく必要があります。
- 取得後、XMLファイルはデスクトップに保存され、変更された場合を除き、毎回再取得する必要はありません。
- その他の MapTasker 機能では、まず Android デバイスで、特定の機能の実行許可を求めるメッセージが表示されます。

### 3
**AI サポート**

AI 分析は GUI を通じてのみ利用可能です。分析を実行できるのは単一の Project、Profile、Task、または Scene のみです。サーバーベースの OpenAi（ChatGPT）、Gemini、Anthropic、およびローカルベースの Llama モデルがサポートされています。

Llama ベースのモデルは [Ollama](https://ollama.com/) を介してサポートされており、デスクトップにサーバーを設定するために手動でダウンロード、インストールし、一度実行する必要があります。Llama モデルがまだロードされていない場合、MapTasker はそれを動的にロードします。

MapTaskerには、AIサポート用のライブラリ（OpenAI、Anthropic、Google、Ollama）は含まれておらず、MapTaskerが自動的にインストールすることはありません。AI分析をご利用になりたい場合は、`ai`エクストラ（`pip install "maptasker[ai]"`または`uv add "maptasker[ai]"`）をインストールしてMapTaskerをご利用ください。必要なライブラリがインストールされていない状態で分析を実行すると、MapTaskerは不足しているパッケージ名とインストールコマンドを警告として表示します。このため、AIを使用する予定がない場合は、余計なオーバーヘッドを避けることができます。

## アプリケーションの編集と分析に関する注意事項
**MapTasker の編集と分析に関する注意事項**

詳細については、[注意事項](https://github.com/mctinker/Map-Tasker/blob/Master/caveats.md) をご覧ください。

## To-Do リスト（特定の順序はありません）

- [x] 類似のタスクを特定し、コピー＆ペーストで作成されたタスクの中から、わずかな違いがあるものを探し出し、統合を提案する機能

- [x] Live Run Monitor：電話上でどの Profile と Task がトリガーされるかをライブストリーム表示し、Diagram View でハイライト

- [ ] Map 内の簡単な説明：AI が作成し、キャッシュされ、編集可能な、各 Profile と Task の 1 行要約

- [ ] ドキュメントサイトのエクスポート：Project、Profile、Task、Scene ごとに 1 ページずつ、呼び出しダイアグラムを含む相互リンクされた Markdown または HTML ページ一式

- [ ] ヒートマップを使用して、特定の期間における実際の状況を可視化し、どのような状況で火が発生するかを把握する。

- [ ] 類似度の高いタスク検出機能：コピー＆ペーストされたタスクの中から、わずかな違いがあるものを検出し、統合を提案する機能

## プライバシーに関する声明

以下に記載（ネットワークトラフィック）されているもの以外、情報は一切、ネットワークを介して収集され、私や他の第三者に送信されることはありません。

AI APIキーは、お使いのOSのキーチェーン（macOSではKeychain、WindowsではCredential Manager、LinuxではSecret Service）に保存されます。キーチェーンがない環境では、代わりに設定フォルダ内にファイルとして保存され、あなただけがアクセスできるようになります。

エラーを報告する際には、エラーの出力ログファイルと XML ファイルの提供を求められる可能性が高く、これらはプログラムのデバッグにのみ使用され、その後直ちに削除されます。

ネットワークトラフィックは以下のとおりです：

- Android デバイスから XML データを直接取得する際に発生するローカル LAN 上の通信量。
- 1日に1回、起動時にpypi.orgを確認し、新しいバージョンが利用可能かどうかをチェックします。
- GUIで「アップデート」が選択された場合、pypi.org（`pip`経由）からプログラムを更新します。
- GUIで「新機能」が選択されている場合、「<https://github.com/mctinker/Map-Tasker>」にあるファイル「Changelog.md」を読み込みます。
- TaskerNetでアップデートを確認する際に、「taskernet.com」に共有プロジェクト、プロファイル、またはタスクに関する情報を問い合わせます。この問い合わせには、共有リソースのアドレス、MapTaskerの名前とバージョンが含まれます。設定情報は一切送信されません。
- AI解析結果を保存する際に、'ipinfo.io'に現在時刻を問い合わせ、ファイルに日付情報を付加します。'ipinfo.io'は、アクセスするすべてのウェブサイトと同様に、あなたの公開IPアドレスを認識します。
- 「問題を報告」をクリックすると、ブラウザでGitHubのIssueページが開きます。「診断情報をコピー」をクリックすると、パス、名前、キーなどの情報が削除されたレポートがクリップボードにコピーされます。この操作でデータが送信されることはなく、ご自身で内容を確認し、必要な場所に貼り付けてください。
- LAN経由（MCP）での制御は、ローカルネットワーク上のスマートフォンとのみ通信します。
- AI分析機能を使用する際は、OpenAIのいずれかのモデルに対してapi.openai.comを使用してください。MapTaskerの出力は、標準API呼び出しを通じてサーバーに送信され、分析が行われます。Claude（Anthropic）やGemini（Google）の場合も同様です。
- AI分析機能の実行時に、新しいバージョンのローカルAIモデルと更新されたAIモデルが「<https://ollama.com/library>」から読み込まれます。
- 「<img src=https://...>」HTMLタグで定義された画像や動画のホットリンクは、TaskerのアクションラベルやTaskerNetの説明に表示され、クリックされるとアクセスされます。例：imgur.com、YouTube、Dropbox、Google Driveなど。

## コントリビューション

コントリビューションを歓迎します！MapTasker への貢献方法には以下のようなものがあります：

**バグの報告：**

- バグを見つけた場合は、[GitHub Issuesページ](https://github.com/mctinker/Map-Tasker/issues)で問題を開くようお願いいたします。
- 可能な限り詳細な情報を記載してください:
  - バグを再現するための手順
  - 期待される動作と実際の動作。
  - お使いのオペレーティングシステムとPythonのバージョン。
  - MapTasker のバージョン。
  - 関連するTaskerのXMLファイルの一部（該当する場合、および機密情報が含まれていないことを確認してください）。
  - `maptasker.log`ファイルが`-debug`オプションで生成された場合。

**改善の提案：**

- GitHub で issue を開き、提案内容を説明してください。
- 使用例と、この改善がなぜ有益であるかを説明してください。

**Pull Request：**

- コードで貢献したい場合：
    1. リポジトリを fork してください。
    2. 機能やバグ修正のための新しい branch を作成してください（例：`feature/new-output-format` や `fix/xml-parsing-error`）。
    3. 変更を加えてください。
    4. コードが Black のコードスタイルに準拠していることを確認してください（バッジに示されているとおり）。
    5. 該当する場合は `tests/` ディレクトリに変更に対するテストを追加してください。
    6. すべてのテストが通ることを確認してください。
    7. `Master` branch に pull request を送信してください。

**コードスタイル：**

- このプロジェクトはコードフォーマットに [Ruff](https://docs.astral.sh/ruff/formatter/) を使用しています。あなたの貢献が Ruff でフォーマットされていることを確認してください。

MapTasker の改善にご協力いただき、ありがとうございます！

## 既知の問題

[Taskometer](https://github.com/Taskomater/Tasker-XML-Info)

[©Connor Talbot 2021、Clippy のために](https://github.com/con-dog/clippy)

[Ollama](https://ollama.com/)、[OpenAi](https://openai.com/)、[Claude AI](https://claude.ai)、[Gemini AI](https://gemini.google.com/)

[NiceGui](https://nicegui.io/)

[!["Buy Me A Coffee"](../documentation_images/coffee.png)](https://www.buymeacoffee.com/mctinker)
