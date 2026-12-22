<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="../documentation_images/maptasker_logo_dark.png">
    <img src="../documentation_images/maptasker_logo_light.png" alt="MapTasker">
  </picture>
</p>

<div align="center">

![PyPI](https://img.shields.io/pypi/v/maptasker)
![PyPI - 다운로드](https://img.shields.io/pypi/dm/maptasker?color=green&label=downloads)
![다운로드](https://static.pepy.tech/personalized-badge/maptasker?period=total&units=international_system&left_color=grey&right_color=green&left_text=downloads)
![파이썬](https://img.shields.io/python/required-version-toml?tomlFilePath=https%3A%2F%2Fraw.githubusercontent.com%2Fmctinker%2FMap-Tasker%2Frefs%2Fheads%2FMaster%2Fpyproject.toml)
![PyPI - 라이선스](https://img.shields.io/pypi/l/maptasker)
![](https://tokei.rs/b1/github/mctinker/Map-Tasker)
[![Sourcery](https://img.shields.io/badge/Sourcery-enabled-brightgreen)](https://sourcery.ai)
[![코드 스타일: ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)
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

> 이 번역은 자동으로 생성되었습니다. 내용에 차이가 있는 경우 [원본 영어 README](../README.md)가 우선합니다.

Tasker의 백업 파일 또는 내보낸 XML 파일을 사용하여 데스크톱 브라우저(macOS, Windows 11 또는 Linux)에서 Tasker 프로젝트, 프로필, 작업 및 장면을 확인, 편집 및 분석합니다.

구성 맵(Configuration Map)...
![MapTasker 구성 맵: 하나의 project와 그 profiles, tasks를 색상으로 구분된 들여쓰기 개요로 표시하며, 각 task의 번호가 매겨진 action과 그 설정이 아래에 나열됨](../documentation_images/intro.png)

다이어그램 맵(Diagram Map)...
![MapTasker 다이어그램 맵: project와 그 profiles가 상자로, 그 아래에 tasks가 그려져 있고, 어떤 task가 어떤 task를 호출하는지 선으로 표시되며, 하나의 호출 경로가 강조됨](../documentation_images/Introd.png)

[[더 많은 예시]](<https://github.com/mctinker/Map-Tasker/wiki#sample-output>)

이것은 [Tasker](https://tasker.joaoapps.com/)를 보완하는 애플리케이션으로, 웹 브라우저에서 실행되도록 설계되었습니다 (참고 [노트 1](#1)).

제 Tasker Project/Profile/Task/Scene이 점점 관리하기 어려워졌고, 휴대폰 화면이 너무 작아 탐색하기 힘들다는 것을 알게 되었습니다. 그래서 로컬 데스크톱 드라이브에 저장한 Tasker 백업 XML 파일을 기반으로, 웹 브라우저에서 전체 구성의 완전한 맵을 제공하는 Python 프로그램을 작성했습니다.

시간이 지나면서 Tasker 객체를 편집하고 Tasker 구성을 심층 분석할 수 있는 기능을 포함해 많은 추가 옵션을 제공함으로써 이 맵을 개선해 왔습니다.

Tasker 백업 또는 기타 Tasker 내보내기 XML은 수동으로 PC/Mac/Linux/클라우드 드라이브에 업로드할 수도 있고, 이 프로그램이 Android 기기에서 직접 가져올 수도 있습니다 (참고 [노트 2](#2)).

## 기능

### 구성 확인

- 출력 상세 수준을 선택하세요. 요약된 개요부터 구성의 매우 상세한 정보까지 제공됩니다.
- 단일 프로젝트, 프로필, 작업 또는 장면만 표시하거나, 전체 XML 구성을 표시합니다.
- 프로필 및 작업 조건 포함/제외: 상태, 이벤트 등
- 모든 항목을 그대로 스트리밍하거나, 모든 필드를 정렬하여 보기 좋게 출력합니다.
- 전체 Tasker 구성을 다이어그램으로 표시하고 작업 흐름도 함께 보여줍니다.
- 화면 테마 변경: '밝게' 또는 '어둡게' 모드를 선택하고, 원하는 글꼴과 결과 창의 다양한 요소 색상을 설정하세요.
- 프로젝트, 프로필, 작업 이름을 기울임꼴, 굵게, 강조 또는 밑줄로 표시하여 강조합니다.
- TaskerNet 설명 및/또는 Tasker 설정을 포함합니다.
- 복잡한 구성의 경우, 프로젝트, 프로필, 작업 및 장면으로 연결되는 바로 가기 링크 사전(dictionary)을 선택적으로 포함할 수 있습니다.
- 향상된 검색 및 구조화된 '찾기/바꾸기' 기능.
- 프로젝트, 프로필, 작업, 씬에 메모와 태그를 추가합니다.
- 특정 조건(상태 또는 이벤트)을 기반으로 '어떤 상황에서 동작이 실행될지' 결정합니다.

### 편집 및 변경

- 프로젝트, 프로필, 작업, 장면을 추가하고 편집합니다.
- 다른 XML 파일에서 Tasker 객체와 모든 관련 항목을 가져옵니다.
- 기존 Scene을 Scenes V2 초안으로 변환합니다.
- 전역 변수를 관리합니다. 각 변수가 설정 및 사용되는 위치를 확인하고, 모든 곳에서 변수의 이름을 변경하거나, 값을 수정하고, 휴대폰으로 보낼 수 있습니다.
- 사용자가 읽을 수 있는 모든 텍스트(Flash, 알림, 음성 출력, 대화 상자, 장면 레이블)를 표 형식으로 추출하여 번역하거나 편집하고, 편집된 텍스트를 다시 적용합니다.
- 이름 지정 및 구조 규칙을 적용하고, 큰 프로젝트를 더 작은 프로젝트로 분할합니다.
- 프로젝트 간의 종속성: 다른 프로젝트에 있는 작업, 장면 및 전역 변수를 사용하는 프로젝트와 함께 분리해야 하는 프로젝트를 확인합니다.

### 분석 및 확인

- Tasker XML 파일과 구성 전체에서 사용되는 다양한 변수의 상태를 분석합니다.
- '작업'이 너무 많은 작업을 포함하고 있어 여러 개의 '작업'으로 분할하는 것이 더 효율적인 작업과 서로 유사한 작업을 찾아냅니다.
- 호환성 검사: 현재 구성에서 사용하는 액션, 이벤트, 상태 중 어떤 것이 대상 Tasker 버전보다 최신 버전에서 추가된 것인지 확인하고, 각 요소가 어디에서 사용되는지 확인합니다.
- 누락된 리소스: 작업에서 참조하는 파일, 폴더, 이미지, 사운드, 장면, 앱을 찾아 휴대폰에 없는 경우 추가합니다.
- Task가 Android 기기 외부에서 사용하는 모든 요소와 외부에서 들어오는 모든 요소를 파악합니다.
- 플러그인 대체 안내: Tasker에서 직접 지원하는 플러그인, 해당 플러그인을 대체하는 내장 기능, 그리고 플러그인이 사용되는 위치를 찾습니다.
- 새 휴대폰 설정 점검 목록: 새 휴대폰에 설치, 권한 부여, 입력 및 활성화해야 할 모든 항목을 기존 휴대폰 설정과 비교하여 점검하고, 진행 상황을 저장합니다.
- AI 분석 옵션을 사용하여 특정 프로젝트, 프로필, 작업 또는 장면을 서버 기반의 ChatGPT/Claude/Gemini 또는 로컬 기반의 Llama(Ollama를 통해) 지원 모델을 사용하여 분석합니다.
- 로드된 XML 파일과 XML 파일을 비교하고, 특정 날짜 이후의 변경 사항을 목록으로 표시하며, 코드 개선 여부를 확인하기 위한 추세 분석을 수행합니다.
- Task의 실행 흐름을 단계별로 확인하고, 서로 다른 실행 결과를 비교합니다.
- 배터리 소모가 많은 부분을 찾아보세요.

### Android 기기와 함께 작업

- 내보낸 XML 파일을 사용하거나 Android 기기에서 XML 파일을 직접 가져와서 구성 매핑을 수행합니다.
- 프로젝트, 프로필, 작업 및 장면을 Android 기기의 Tasker로 다시 전송합니다.
- Android 기기에서 실시간 모니터를 실행하여 어떤 프로필과 작업이 실행되는지 확인합니다.
- TaskerNet에서 프로젝트, 프로필 및 작업 업데이트를 확인하고, 업데이트가 있는 경우 적용합니다.
- Tasker 6.8.1 베타 버전 이상을 사용하는 경우, 이 컴퓨터를 휴대폰과 연결하여 Tasker의 LAN 제어(MCP) 기능을 사용하고, 휴대폰 설정을 변경하기 전에 확인하는 콘솔에서 해당 도구를 실행하세요.

### 원하는 대로 실행

- 명령줄 또는 GUI 인터페이스. 상태 확인, 비교, 변경 사항, 추세 분석 및 내보내기 기능도 창 없이 실행하여 매일 밤 검사를 수행할 수 있습니다(자세한 내용은 [명령줄을 통한 보고서 생성](#reports-from-the-command-line)을 참조).
- 실행 시간 설정을 저장하고 복원합니다.
- 새 버전 자동 확인 및 선택적 설치.
- ‘문제 보고’ 아래의 ‘진단 정보 복사’를 사용하면 버전, 시스템 정보, 최근 문제와 함께 경로, 이름, 키 정보가 제거된 내용이 클립보드에 복사됩니다. 이렇게 하면 문제 보고서에 문제의 원인을 파악하는 데 필요한 정보가 모두 포함됩니다.

## 프로그램 종속성

### - Python 3.11 이상 버전

### - 전체 또는 부분 Tasker XML 파일: backup.xml 또는 기타 Tasker 내보내기 XML 파일

&nbsp;&nbsp;&nbsp;Tasker 버전 5 또는 버전 6에서 생성된, 데스크톱에 있는 내보낸 XML 파일(예: backup.xml)을 찾아 지정하라는 안내가 표시됩니다. 선택적으로 Android 기기에서 직접 가져올 수도 있습니다 (참고 [노트 2](#2)).

### - AI 분석

&nbsp;&nbsp;&nbsp;서버 기반 분석을 사용하는 경우 유효한 API 키가 필요하며, 로컬 분석을 위해서는 Ollama 설치가 필요합니다 (참고 [노트 3](#3)).

## 설치

이 프로그램과 모든 전제 조건은 약 230MB의 공간을 차지합니다. 가상 환경(옵션 2)에 설치하는 것이 권장됩니다.

| | pip| uv |
|---|---|---|
| 설치| `python -m pip install maptasker -U` | `uv add maptasker` |
| AI 분석을 사용하여 설치| `python -m pip install "maptasker[ai]" -U` | `uv add "maptasker[ai]"` |
| 실행| `maptasker` | `uv run maptasker` |

AI 분석 기능에는 추가 라이브러리(OpenAI, Anthropic, Google, Ollama)가 필요합니다. MapTasker는 자동으로 설치해주지 않으므로, 사용하려면 두 번째 행에 표시된 대로 `ai` 추가 기능을 포함하여 MapTasker를 설치하세요.

### 가상 환경에 설치 중

`xxx`는 가상 환경을 설정하려는 디렉터리입니다.

2- 가상 환경에 설치하려면, 터미널/명령 프롬프트에 다음 명령어를 입력하십시오:

```
cd xxx
python -m venv venv
source venv/bin/activate          # macOS/Linux
venv\Scripts\activate             # Windows
pip install maptasker
```

  ...또는...

```
cd xxx
uv venv
source .venv/bin/activate         # macOS/Linux
.venv\Scripts\activate            # Windows
uv pip install maptasker
```

## 사용법

### 빠른 시작

1. `maptasker`(또는 `uv run maptasker`) 실행. MapTasker 창에서 브라우저 탭이 `http://127.0.0.1:8080`에서 열리거나, 8080 포트가 사용 중인 경우 다음 사용 가능한 포트에서 열립니다.
2. 오른쪽 패널의 **실행** 섹션에서 구성을 불러옵니다.
   - **로컬 XML 파일 선택**: 이 컴퓨터에서 Tasker 백업 또는 내보낸 XML 파일을 선택합니다.
   - **데모 구성 불러오기**: 사용 가능한 구성이 없는 경우, 예시 설정을 불러와서 살펴보세요.
   - **Android 기기에서 XML 가져오기**: 휴대폰에서 가져옵니다(“[참고 2](#2)” 참조).
3. **표시 보기** 아래의 **맵**, **다이어그램** 또는 **트리**를 클릭합니다. 왼쪽의 옵션(세부 수준, 조건, 이름, 글꼴)이 표시되는 내용을 결정합니다.
4. 오른쪽 패널 상단의 **명령어 찾기...** 입력란에 원하는 도구(예: 상태 검사, 호환성 검사 또는 누락된 리소스)를 입력하여 검색하세요.

### 명령줄에서의 리포트<a id="reports-from-the-command-line"></a>

Health Check, Compare, Changes Since, Export, 폴더 감시(watch)는 창 없이 실행되므로, 매일 밤 Tasker 백업을 자동으로 확인할 수 있습니다 (`cron`, 작업 스케줄러, `launchd` 또는 CI 작업을 통해):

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

- **`-file`**는 백업을 수행하거나 폴더를 사용합니다(가장 최신 버전의 `.xml` 파일이 사용됨). **`-outdir`**는 파일이 저장될 위치를 선택하며, **`-save`**는 창과 마찬가지로 보고서를 파일로 저장합니다.
- **보고서만 표준 출력으로 전송되고, 나머지는 모두 표준 오류로 전송되므로 `maptasker -healthcheck -file backup.xml > report.txt`는 깔끔한 보고서를 생성합니다.**

- **변경 기록.** 불러온 백업은 구성 변경 기록에 저장되며, `-changes_since`가 이 기록을 읽습니다.
  - `-watch FOLDER`는 `FOLDER`에 새롭게 생성된 모든 완전 백업 파일의 날짜를 기록하며, 따라서 MapTasker를 열지 않은 날에도 백업 기록이 쌓입니다.
  - `-watch FOLDER -once`는 예약된 작업을 한 번 실행합니다.
  - 히스토리는 MapTasker가 실행되는 디렉터리의 `MapTasker_Timeline` 폴더에 저장되므로, 예약된 작업은 창에서 사용하는 것과 동일한 폴더를 가리키도록 `-history_dir`를 사용해야 합니다.

- **다른 내용은 변경되지 않습니다.** 이 실행은 브라우저를 열거나 창에 저장된 설정을 다시 쓰지 않습니다.

- **종료 코드**를 사용하면 스크립트가 결과에 따라 작동하도록 할 수 있습니다.

  | 코드 | 의미 |
  |---|---|
  | 0 | 완료되었으며 보고할 내용이 없음 |
  | 10 | 리포트에서 무언가를 발견함: Health Check 오류(경고를 포함하려면 `-fail_on warning`, 무시하려면 `-fail_on never`) 또는 차이점 |
  | 11 | `-changes_since`가 비교할 이전 구성이 없음 (첫 실행이 기록(history)을 시작함) |
  | 1 | 프로그램 오류 |
  | 2 | 파일을 쓸 수 없음(사용할 수 없는 `-outdir` 폴더 포함), 또는 출력을 생성할 수 없음 |
  | 3 | 파일이 유효한 Tasker 백업이 아님 |
  | 5 | 요청한 단일 Project, Profile 또는 Task(`-project`, `-profile` 또는 `-task`)를 찾을 수 없음 |
  | 6 | 파일이 지정되지 않았거나, 파일/폴더가 존재하지 않음 |
  | 7 | 잘못된 옵션, 예를 들어 잘못된 색상, 알 수 없는 `-fail_on` 값, 또는 파일을 자기 자신과 비교하는 경우 |
  | 8 | Tasker 서버를 실행 중인 Android 기기에 대한 요청이 실패함 |

## 프로그램 출력

MapTasker는 데스크톱과 Android 기기 모두에 여러 출력 파일을 생성합니다.

MapTasker가 생성하는 출력의 전체 목록은 [위키(wiki)](https://github.com/mctinker/Map-Tasker/wiki/Generated-Output)를 참조하세요.

## 자세히: [[실행 옵션]](https://github.com/mctinker/Map-Tasker/wiki/Runtime-Options)&nbsp;&nbsp;&nbsp;[[샘플 출력]](https://github.com/mctinker/Map-Tasker/wiki#sample-output)

## 프로젝트 구조

주요 파일과 그 용도에 대한 간략한 개요입니다:

- `maptasker/`: 핵심 애플리케이션 코드 포함.
  - `maptasker/src/`: MapTasker의 로직을 위한 주요 파이썬 소스 파일, 계층별 하위 패키지로 구성됨
    (하나의 층은 그 위에 있는 층에서만 데이터를 가져올 수 있으며, `lint-imports`는 이를 강제합니다):
    - `gui/`: NiceGUI 창, 대화 상자 및 해당 이벤트 처리기.
    - `device/`: Tasker 앱이 안드로이드 장치에서 Tasker의 HTTP 서버를 통해 수행하는 작업.
    - `mapops/`: 대량 교체, 리팩토링, 수리, 복구 및 초안 작성; TaskerNet 및 준비 도구.
    - `analysis/`: 구성에 대해 묻는 읽기 전용 질문
    - `mapgen/` 및 `edit/`: 백업 로드 및 맵 생성, 그리고 맵, 프로필, 프로젝트 및 시퀀스 편집기 사용.
    - `core/`: 실행 상태, Tasker 액션 테이블 및 공유 유틸리티.
    - `mapit.py`, `progargs.py`, `runcli.py`, `rungui.py`, `clireports.py`: 진입 지점.
  - `maptasker/assets/`: 애플리케이션에서 사용되는 아이콘, 이미지, JSON 데이터와 같은 정적 자산.
  - `maptasker/locale`: 번역을 위한 언어 파일.
- `documentation_images/`: 이 README 및 기타 문서에 사용된 이미지.
- `tools/`: 개발 과정에서 사용된 도구.
- `tests/`: 코드 품질을 보장하기 위한 테스트 스크립트 및 관련 파일 포함.
- `maptasker/main.py`: `maptasker` 명령 뒤에 위치한 진입 지점입니다. 복제된 저장소에서 `python -m maptasker.main`를 실행합니다.
- `LICENSE`: 이 프로젝트에 사용되는 MIT 라이선스 파일.
- `README.md`: 이 파일.
- `Changelog.md`: 각 버전에서 이루어진 변경 사항의 기록.
- `pyproject.toml`: 프로젝트 메타데이터 및 빌드 시스템 설정.

## 라이선스

이 프로젝트는 [MIT 라이선스](../LICENSE)에 따라 라이선스가 부여됩니다.

MIT 라이선스는 매사추세츠 공과대학교(MIT)에서 시작된 허용적(permissive) 자유 소프트웨어 라이선스입니다. 허용적 라이선스로서, 재사용에 대해 매우 제한적인 제약만을 두므로 라이선스 호환성이 높습니다.

간단히 말해, 이는 다음을 자유롭게 할 수 있다는 의미입니다:

- **사용**: 어떤 목적으로든(상업적 또는 개인적) 소프트웨어를 사용할 수 있습니다.
- **수정**: 소프트웨어를 수정할 수 있습니다.
- **배포**: 원본 또는 수정된 소프트웨어를 배포할 수 있습니다.
- **재라이선스**: 소프트웨어를 재라이선스할 수 있습니다.

다음을 수행해야 합니다:

- **저작권 포함**: 소프트웨어의 상당한 부분에 원본 저작권 고지와 라이선스 자체를 포함해야 합니다.

소프트웨어는 어떠한 형태의 보증 없이 "있는 그대로(AS IS)" 제공됩니다. 전체 라이선스 텍스트는 [LICENSE](../LICENSE) 파일을 참조하세요.

## 문제 해결 및 FAQ

**Q: Windows의 메모장(Notepad)에서 `MapTasker_Map.txt` 다이어그램이 잘못 정렬되어 보입니다.**

A: 메모장이 이 파일의 간격을 올바르게 처리하지 못할 수 있습니다.

Notepad++, VS Code 또는 Typepad와 같은 다른 텍스트 편집기를 사용하는 것이 권장됩니다(그리고 `.txt` 파일의 기본값으로 설정하세요). '자동 줄 바꿈'이 꺼져 있고 고정폭 글꼴이 사용되고 있는지 확인하세요.

**Q: Android 기기에서 직접 Tasker XML 파일을 가져오려면 어떻게 하나요?**

A: 전제 조건:

1- 브라우저와 Android 기기가 동일한 로컬 네트워크에 있어야 합니다.

2- 다음은 대상 Android 기기에 설치되어 있고 모든 프로필이 활성화된 두 가지 샘플 Tasker 프로젝트입니다.

  ['HTTP 서버 예제' Tasker 프로젝트](https://taskernet.com/shares/?user=AS35m8ne7oO4s%2BaDx%2FwlzjdFTfVMWstg1ay5AkpiNdrLoSXEZdFfw1IpXiyJCVLNW0yn&id=Project%3AHttp+Server+Example)
['Tasker HTTP API' Tasker 프로젝트](https://taskernet.com/shares/?user=AS35m8l2%2FwhEId3sxz1jQWC8bgdrFTfNum%2BukXm6kwMk%2F4aLMYkmj8YbXhSTAjxapw%3D%3D&id=Project%3ATasker+HTTP+API)

자세한 내용은 이 README 파일의 [참고 2](#2) 섹션에서 확인할 수 있습니다.

**Q: 중국어, 한국어 또는 일본어 이름에 대해 다이어그램 연결선이 잘못 정렬됩니다.**

A: 이것은 다이어그램 작성 라이브러리에서 이러한 언어의 글꼴 메트릭과 관련된 알려진 문제입니다.

**Q: 일부 Task action과 Profile state/event는 왜 편집/추가할 수 없나요?

A: 경우에 따라 이러한 action, event 또는 state는 Android 및/또는 Tasker 내부에서만 사용할 수 있는 정보를 필요로 합니다. 이러한 항목의 편집을 허용하면 Task 또는 Profile이 불완전해져 Tasker 오류가 발생할 수 있습니다.

## 노트

"문제 해결 및 FAQ" 섹션에서 언급된 일부 사항에 대한 세부 정보는 추가적인 맥락을 위해 여기에 보존되어 있습니다.

### 1
**Windows 11 관련 사항:**

- Windows 11만 지원됩니다. 이전 버전의 Windows는 지원되지 않습니다.
- 메모장에서 `MapTasker_Map.txt` 표시 문제가 있는 경우, Typepad와 같은 다른 텍스트 편집기를 사용하고 `.txt` 파일의 기본값으로 설정하세요.

### 2
**Android에서 XML을 직접 가져오기:**

Tasker XML 파일을 직접 가져오려면:

- 데스크톱과 Android 기기가 동일한 로컬 네트워크에 연결되어 있고 Tasker가 실행 중인지 확인하십시오.
- ['Http Server 예제' Tasker 프로젝트](https://taskernet.com/shares/?user=AS35m8ne7oO4s%2BaDx%2FwlzjdFTfVMWstg1ay5AkpiNdrLoSXEZdFfw1IpXiyJCVLNW0yn&id=Project%3AHttp+Server+Example)와 ['Tasker HTTP API' Tasker 프로젝트](https://taskernet.com/shares/?user=AS35m8l2%2FwhEId3sxz1jQWC8bgdrFTfNum%2BukXm6kwMk%2F4aLMYkmj8YbXhSTAjxapw%3D%3D&id=Project%3ATasker+HTTP+API)가 모두 Android 기기에 설치되어 활성화되어 있어야 하며, 서버가 실행 중이어야 합니다. "GD HTTP 정보 업데이트" 작업을 실행하고 (처음 실행할 때만) 메시지가 표시되면 Google Drive ID를 입력해야 합니다.
  - 참고: MapTasker는 'HTTP 서버 예제'를 자동으로 설치하는 옵션을 제공합니다. 이 옵션은 'Android 장치에서 XML 가져오기' 패널에서 찾을 수 있습니다. 하지만 이 기능을 사용하려면 'Tasker HTTP API'가 미리 설치되어 있어야 합니다.
- XML 파일이 검색되면 바탕 화면에 저장되며, 내용이 변경되지 않는 한 계속해서 다시 검색할 필요가 없습니다.
- 다양한 MapTasker 기능은 먼저 Android 기기에서 해당 기능을 실행할 수 있도록 권한을 요청합니다.

### 3
**AI 지원**

AI 분석은 GUI를 통해서만 사용할 수 있습니다. 단일 Project, Profile, Task 또는 Scene만 사용하여 분석을 실행할 수 있습니다. 서버 기반 OpenAi(ChatGPT), Gemini, Anthropic 및 로컬 기반 Llama 모델이 지원됩니다.

Llama 기반 모델은 [Ollama](https://ollama.com/)를 통해 지원되며, 데스크톱에 서버를 설정하기 위해 직접 다운로드, 설치 및 한 번 실행해야 합니다. Llama 모델이 아직 로드되지 않은 경우 MapTasker가 이를 동적으로 로드해 줍니다.

MapTasker에는 AI 지원 라이브러리(OpenAI, Anthropic, Google 및 Ollama)가 포함되어 있지 않으며, MapTasker는 자동으로 설치하지 않습니다. AI 분석을 사용하려면 `ai` 추가 기능(`pip install "maptasker[ai]"` 또는 `uv add "maptasker[ai]"`)이 포함된 버전의 MapTasker를 설치하십시오. 필요한 라이브러리 없이 분석을 실행하면 MapTasker에서 누락된 패키지 이름과 설치 명령을 알리는 메시지를 표시합니다. 따라서 AI를 사용할 계획이 없다면 불필요한 부담을 줄일 수 있습니다.

## 애플리케이션 편집 및 분석 주의 사항
**MapTasker 편집 및 분석 주의 사항**

자세한 내용은 [주의 사항](https://github.com/mctinker/Map-Tasker/blob/Master/caveats.md) 문서를 참조하십시오.

## 할 일 목록 (특정 순서 없음)

- [x] 리소스 누락 확인: 사용자가 참조하는 파일, 폴더, 이미지, 사운드, 장면 및 앱이 여전히 존재하는지 확인합니다.

- [x] Live Run Monitor: 휴대폰에서 어떤 Profile과 Task가 트리거되는지 실시간 스트리밍하고 Diagram View에서 강조 표시

- [ ] Map 내 쉬운 설명: AI가 작성하고 캐시되며 편집 가능한, 각 Profile과 Task에 대한 한 줄 요약

- [ ] 문서 사이트 내보내기: Project, Profile, Task, Scene마다 하나씩, 호출 다이어그램이 포함된 상호 연결된 Markdown 또는 HTML 페이지 모음

- [ ] 실시간 데이터와 기간별 데이터를 시각화하여 화재 발생 위치 및 빈도를 파악

- [ ] 유사한 항목 검색 기능: 약간의 차이만 있는 복사/붙여넣기된 작업들을 찾아 병합 제안 제공

## 개인정보 보호 정책

아래(네트워크 트래픽)에 나열된 것을 제외하고는, 어떠한 정보도 네트워크를 통해 수집되어 저 또는 다른 제3자에게 전송되지 않습니다.

AI API 키는 운영 체제의 키체인에 저장됩니다(macOS의 Keychain, Windows의 Credential Manager, Linux의 Secret Service). 키체인이 없는 시스템에서는 대신 사용자 구성 폴더에 파일로 저장되며, 해당 파일은 사용자만 읽을 수 있습니다.

오류를 신고할 경우, 오류의 출력 로그 파일과 XML 파일을 제공하라는 요청을 받을 가능성이 높으며, 둘 다 프로그램 디버깅에만 사용된 후 즉시 삭제됩니다.

네트워크 트래픽은 다음과 같습니다:

- Android 기기에서 XML 파일을 직접 가져올 때 발생하는 로컬 LAN 트래픽.
- 하루에 한 번 시작 시, pypi.org를 확인하여 새 버전이 있는지 확인합니다.
- GUI에서 ‘업데이트’를 선택한 경우 pypi.org(`pip`를 통해)에서 프로그램을 업데이트합니다.
- GUI에서 "새로운 기능"이 선택된 경우 '<https://github.com/mctinker/Map-Tasker>'에서 'Changelog.md' 파일을 읽습니다.
- TaskerNet에서 업데이트를 확인할 때 'taskernet.com'에 공유된 프로젝트, 프로필 또는 작업에 대해 문의합니다. 요청에는 공유 주소, MapTasker의 이름 및 버전이 포함되며, 사용자의 구성 정보는 포함되지 않습니다.
- AI 분석 결과가 저장될 때 'ipinfo.io'에 현재 시간대를 문의하여 파일에 날짜 정보를 추가합니다. ipinfo.io는 사용자의 공개 IP 주소를 확인하며, 이는 방문하는 모든 웹사이트에서 수행하는 작업과 동일합니다.
- '문제 보고'를 클릭하면 브라우저에서 GitHub 문제 페이지가 열립니다. '진단 정보 복사'는 경로, 이름, 키 정보를 제외한 보고서를 클립보드에 복사만 합니다. 어떠한 정보도 전송되지 않으며, 사용자가 직접 보고서를 확인하고 붙여넣어야 합니다.
- LAN(MCP)을 통해 제어할 때, 연결은 로컬 네트워크 내의 휴대폰과만 이루어집니다.
- OpenAI 모델을 사용하여 AI 분석을 수행할 때 api.openai.com을 사용하세요. MapTasker의 결과는 분석을 위해 표준 API 호출을 통해 서버로 전송됩니다. 마찬가지로 Claude(Anthropic) 및 Gemini(Google)에도 적용됩니다.
- AI 분석 기능을 실행할 때 '<https://ollama.com/library>'에서 새 버전 및 업데이트된 로컬 AI 모델이 로드됩니다.
- Tasker 작업 라벨 및 TaskerNet 설명에 정의된 '<img src=https://...>' HTML 태그를 통해 지정된 이미지 및 비디오 소스 핫링크는 클릭 시 접근됩니다. 예: imgur.com, YouTube, Dropbox, Google Drive 등

## 기여하기

기여를 환영합니다! MapTasker에 기여할 수 있는 몇 가지 방법은 다음과 같습니다:

**버그 신고:**

- 버그를 발견하신 경우, [GitHub Issues 페이지](https://github.com/mctinker/Map-Tasker/issues)에 문제를 제기해 주시기 바랍니다.
- 가능한 한 자세한 정보를 포함해 주세요:
  - 버그를 재현하는 방법
  - 예상되는 동작 및 실제 동작
  - 사용 중인 운영체제 및 파이썬 버전.
  - MapTasker 버전.
  - 귀하의 Tasker XML 파일의 관련 부분 (해당하는 경우, 그리고 민감한 정보가 포함되지 않도록 주의).
  - `maptasker.log` 파일이 `-debug` 옵션으로 생성된 경우.

**개선 사항 제안:**

- GitHub에서 issue를 열고 제안 내용을 설명하세요.
- 사용 사례와 이 개선이 왜 유익한지 설명하세요.

**Pull Request:**

- 코드로 기여하고 싶다면:
    1. 리포지토리를 fork하세요.
    2. 기능 또는 버그 수정을 위한 새 branch를 만드세요(예: `feature/new-output-format` 또는 `fix/xml-parsing-error`).
    3. 변경 사항을 적용하세요.
    4. 코드가 Black 코드 스타일을 따르는지 확인하세요(배지에 표시된 대로).
    5. 해당하는 경우 `tests/` 디렉터리에 변경 사항에 대한 테스트를 추가하세요.
    6. 모든 테스트가 통과하는지 확인하세요.
    7. `Master` branch에 pull request를 제출하세요.

**코드 스타일:**

- 이 프로젝트는 코드 포맷팅을 위해 [Ruff](https://docs.astral.sh/ruff/formatter/)를 사용합니다. 기여 내용이 Ruff로 포맷되었는지 확인하세요.

MapTasker를 개선하는 데 도와주셔서 감사합니다!

## 알려진 문제

[Taskometer](https://github.com/Taskomater/Tasker-XML-Info)

[©Connor Talbot 2021, Clippy](https://github.com/con-dog/clippy)

[Ollama](https://ollama.com/), [OpenAi](https://openai.com/), [Claude AI](https://claude.ai), [Gemini AI](https://gemini.google.com/)

[NiceGui](https://nicegui.io/)

[!["Buy Me A Coffee"](../documentation_images/coffee.png)](https://www.buymeacoffee.com/mctinker)
