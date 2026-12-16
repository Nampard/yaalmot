<p align="center">
  <img src="docs/banner.png" width="100%" alt="야알못 — 10구 홈런 챌린지">
</p>

<h2 align="center">첫 공은 한가운데로 갑니다. 열 개 중 몇 개를 넘길 수 있나요?</h2>

<p align="center">
  <strong>야알못</strong>은 웹캠 앞에서 직접 스윙하는 1인 야구 게임입니다.<br>
  처음에는 배트 없이 두 손만 모으면 되는 <strong>손목 모드를 추천합니다.</strong><br>
  분홍 테이프를 붙여 사용하는 <strong>폼 배트 모드는 현재 베타입니다.</strong> 카메라가 없다면 마우스로 도전하세요.
</p>

<p align="center">
  <a href="https://github.com/Nampard/yaalmot/releases/latest/download/Yaalmot-Windows-x64.zip"><strong>⬇ Windows 실행용 ZIP 바로 받기</strong></a><br>
  <sub>Windows 10·11 x64 · Python 설치 없이 압축을 풀고 <code>play.bat</code> 실행</sub>
</p>

<p align="center">
  <a href="#windows">Windows 실행법</a>
  · <a href="#macos">macOS</a>
  · <a href="#첫-타석">첫 타석</a>
  · <a href="#랭킹">랭킹</a>
  · <a href="#조작키">조작키</a>
  · <a href="https://github.com/Nampard/yaalmot/releases">릴리즈 목록</a>
</p>

<p align="center">
  <img src="docs/at-bat.gif" width="864" alt="투수가 공을 던지고 바깥 원이 줄어드는 순간 민트색 스윙 궤적이 공을 가로질러 홈런 500점을 얻는 장면">
  <br>
  <sub>마우스 모드 시연 · 민트색 선은 배트의 타점, 노란 원은 공을 맞힌 자리입니다.</sub>
</p>

## 시작하기

### Windows

1. **[Windows 실행용 ZIP 다운로드](https://github.com/Nampard/yaalmot/releases/latest/download/Yaalmot-Windows-x64.zip)**를 누르세요. Python과 사람 인식 모델이 들어 있습니다.
2. `Yaalmot-Windows-x64.zip`을 오른쪽 클릭하고 **모두 압축 풀기**를 선택하세요.
3. 압축을 푼 `Yaalmot` 폴더에서 **`play.bat`**을 더블클릭하세요. 첫 화면에서 `1`은 웹캠, `2`는 마우스 연습입니다.

#### 자동 업데이트

**v0.1.1 이하를 쓰고 있다면** 위 실행용 ZIP을 한 번만 새 폴더에 풀어 주세요. **v0.2.0 이상**은 기존 폴더에서 **`play.bat`**을 실행하고 업데이트 창에서 **예**를 선택하세요.

- 실행할 때마다 GitHub에서 최신 정식 릴리즈를 확인합니다. 새 버전이 있으면 현재 버전, 새 버전, 다운로드 용량을 보여 줍니다.
- **예**를 누르면 ZIP을 내려받아 무결성과 실행 환경을 검사한 뒤 새 버전으로 바로 시작합니다. **아니요**를 누르면 현재 버전으로 시작하고 다음 실행 때 다시 확인합니다.
- 인터넷이 없거나 확인에 4초 넘게 걸리면 그대로 게임이 열립니다. 설치에 실패해도 기존 버전은 유지됩니다.

업데이트는 `Yaalmot\.updates\버전번호`에 버전마다 약 210 MB씩 보관됩니다. 공간이 부족하면 게임을 종료한 뒤 `.updates` 안에서 쓰지 않는 이전 버전 폴더만 지워도 됩니다. 처음 압축을 푼 폴더의 `runtime`과 실행 파일은 계속 필요합니다. Mac과 가상 환경에서 실행하는 개발용 소스는 자동 업데이트 대상에서 제외됩니다.

<details>
<summary>Code → Download ZIP으로 소스를 받았다면</summary>

폴더 이름이 `yaalmot-main`이면 소스 ZIP입니다. 위의 실행용 ZIP을 받거나, [Python 3.12](https://www.python.org/downloads/release/python-31210/)를 설치한 뒤 `game.py`가 있는 폴더에서 PowerShell을 열어 실행하세요.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\play.bat
```

다음부터는 **`play.bat`**을 더블클릭하면 됩니다.

</details>

### macOS

[Python 3.12](https://www.python.org/downloads/release/python-31210/)를 설치하고 **[소스 ZIP](https://github.com/Nampard/yaalmot/archive/refs/heads/main.zip)**을 풀어 주세요. `game.py`가 있는 `yaalmot-main` 폴더에서 터미널을 열고 실행하세요.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
./play.command
```

다음부터는 **`play.command`**를 더블클릭하세요. 실행 권한이 없다는 메시지가 나오면 같은 폴더에서 `.venv/bin/python game.py`로 실행할 수 있습니다.

## 첫 타석

**첫 화면에서 `1`을 눌러 손목 모드로 시작해 보세요.** 첫 공은 가운데, 두 번째부터는 코스가 바뀌고 세 번째부터는 공이 도착하는 시간도 달라집니다.

| ① 코스를 보세요 | ② 원이 좁혀질 때 스윙하세요 | ③ 타점을 확인하세요 |
| :---: | :---: | :---: |
| ![투수의 손에서 공이 출발하는 순간](docs/release.png) | ![공이 목표점으로 접근하는 모습](docs/pitch.png) | ![스윙 궤적과 홈런 판정](docs/homer.png) |
| 흰 원이 공이 들어올 자리입니다. | 아래 흰 선이 노란 칸의 중앙에 올 때 목표점을 통과하세요. | 결과 옆의 시간 차이로 다음 스윙을 조절하세요. |

| [첫 화면](docs/menu.png)에서 선택 | 타격 방법 |
|---|---|
| **`1` 손목 모드 · 추천** | 어깨부터 골반 아래까지 보이게 서서 두 손을 모으세요. 민트색 점을 노란 원에 2초간 맞추면 시작합니다. 손을 한쪽으로 옮겼다가 목표 높이에서 가로로 휘두르세요. |
| **`1` → `T` 폼 배트 모드 · 베타** | 부드러운 폼 배트 끝에 형광 분홍 테이프를 감으세요. 준비 화면에서 아래 그림처럼 거리를 맞춘 뒤 민트색 점으로 공을 통과하세요. |
| **`2` 마우스 연습** | 목표점 옆에서 왼쪽 버튼을 누른 채 반대편으로 드래그하세요. 커서가 공의 중앙을 지나는 순간이 타격 시점입니다. |

우타자와 좌타자는 첫 화면이나 준비 화면에서 `B`로 바꿉니다. 양방향 스윙 모두 가능합니다. **실내에서는 주변을 충분히 비우고 빈손이나 부드러운 폼 배트를 사용하세요.**

### 몸쪽 낮은 공을 칠 때

![합성 자세로 본 웹캠 준비 화면. 흰색 존의 몸쪽 끝이 우타자는 왼쪽, 좌타자는 오른쪽 등 라인에 맞춰집니다.](docs/backline.png)

웹캠 미리보기에서 **우타자는 흰 사각형의 왼쪽 끝, 좌타자는 오른쪽 끝**을 등 쪽 어깨와 골반을 이은 선에 맞춥니다. 흰 사각형 전체와 손을 낮췄을 때의 두 손이 화면에 들어오도록 서세요.

손목이 몸과 겹쳐 잠깐 인식되지 않으면 직전 손 주변의 무늬를 영상에서 찾아 최대 145ms 동안 움직임을 추적합니다. 손이 화면 밖으로 나가거나 영상이 너무 흐리면 추적이 끊길 수 있습니다. [등 라인과 타점 추적 방식](docs/adr/0016-backline-tracking.md)

### 배트 끝에 테이프를 붙였는데 왜 타점은 안쪽에 있나요?

![두 손의 중심부터 분홍 테이프까지의 거리를 입력하고, 배트 끝에서 약 15cm 안쪽을 스위트 스팟으로 쓰는 그림](docs/bat.png)

**분홍색은 추적할 위치이고, 민트색은 공을 맞힐 위치입니다.** [MLB Statcast의 배트 추적 방식](https://www.mlb.com/news/what-you-need-to-know-about-statcast-bat-tracking)을 참고해 배트 끝에서 손 쪽으로 약 15cm 들어온 곳을 스위트 스팟으로 삼았습니다.

배트를 평소처럼 잡고 **두 손의 중심부터 테이프까지** 재세요. 준비 화면에서 `-`와 `+`로 25~100cm 사이에서 조절할 수 있습니다. 기본값은 76cm입니다.

손목 모드에서는 팔꿈치와 손목 방향으로 가상 배트를 추정합니다. 민트색 띠의 폭은 배럴 지름을 63.5mm로 가정해 그립니다. 웹캠 한 대로 보는 2차원 궤적이므로 실제 배트의 깊이나 비거리는 측정하지 않습니다. [타점 계산과 판정 기준 보기](docs/adr/0008-sweet-spot.md)

## 점수판

| 안타 | 2루타 | 홈런 | 파울 · 헛스윙 · 스트라이크 |
| :---: | :---: | :---: | :---: |
| 100점 | 200점 | **500점** | 0점 |

어떤 결과든 한 공을 씁니다. 홈런 10개면 **5,000점**입니다. 전광판의 안타 수에는 2루타와 홈런도 포함됩니다.

홈런을 노린다면 높이와 타이밍을 함께 맞춰 보세요. 공이 도착하는 순간에서 **앞뒤 65ms 이내**에 공의 중심을 빠르고 수평에 가깝게 가로질러야 합니다. 높이 차이는 게임 화면 기준 19픽셀까지 허용됩니다.

- **−80ms**가 떴다면 0.08초 일찍 휘둘렀습니다. 다음 공은 조금 더 기다려 보세요.
- **+80ms**가 떴다면 0.08초 늦었습니다. 다음 공은 조금 더 빨리 출발하세요.
- 체감한 타이밍과 판정이 매번 같은 방향으로 어긋난다면 웹캠 지연을 조절하세요. 계속 늦게 찍히면 `→`, 빠르게 찍히면 `←`입니다.

## 랭킹

10구를 마치고 **랭킹 등록**을 누르세요. 이니셜이나 닉네임을 최대 10자까지 입력할 수 있습니다. 키보드로 입력하거나 화면 키패드를 마우스로 클릭하거나 터치하세요. 화면의 `한/영`으로 언어를 바꾸고 `Shift`로 쌍자음이나 영문 소문자를 입력할 수 있습니다.

| 이름 입력 | 통합 TOP 10 |
|---|---|
| ![한글 화면 키패드](docs/rank-entry.png) | ![닉네임 옆에 플레이 모드가 표시된 순위표](docs/rank-board.png) |

첫 화면에서 **랭킹**을 누르면 손목·폼 배트·마우스 기록이 한 순위표에 표시됩니다. 이름 옆의 작은 라벨로 모드를 확인하세요. 점수가 높은 순으로 10개까지 남고, 동점이면 먼저 등록한 기록이 앞섭니다. 한 판에 한 번만 등록할 수 있습니다.

이름과 점수, 모드는 현재 사용자 계정에만 저장됩니다. 서버로 전송하지 않습니다. 랭킹 화면에서 **기록 초기화**를 누른 뒤 **모두 삭제**를 선택하면 세 모드의 기록이 모두 지워집니다. 이 작업은 되돌릴 수 없습니다. 아래는 기록 파일의 위치입니다.

- Windows에서는 `%LOCALAPPDATA%\Yaalmot\scores.json`
- macOS에서는 `~/Library/Application Support/Yaalmot/scores.json`

## 조작키

| 키 | 동작 |
|---|---|
| `1` / `2` | 웹캠 타격 / 마우스 연습 |
| `3` | 첫 화면에서 통합 랭킹 보기 |
| `Del` | 랭킹 초기화 창 열기 · `Y`로 모두 삭제, `Esc`로 취소 |
| `R` | 결과 화면에서 랭킹 등록 또는 등록한 순위 보기 |
| `Enter` / `Esc` | 이름 입력 중 등록 / 취소 |
| `B` | 첫 화면·준비 화면에서 우타자와 좌타자 전환 |
| `Space` | 웹캠 준비 화면에서 인식이 끝나면 바로 시작 |
| `C` | 준비 화면에서 카메라 번호 0~3 변경, 경기 중 인식이 멈췄을 때 재연결 |
| `T` | 준비 화면에서 손목과 분홍 테이프 추적 전환 |
| `-` / `+` | 테이프 모드 준비 화면에서 두 손 중심부터 배트 끝까지의 거리 조절 |
| `←` / `→` | 웹캠 지연 보정 10ms씩 조절 · 기본 50ms |
| `P` / `Esc` | 경기 일시 정지 · 정지 중 `P`로 재개, `Esc`로 첫 화면 |
| `Enter` | 결과 화면에서 한 판 더 |
| `M` / `F11` | 소리 / 전체 화면 전환 |

## 카메라와 개인정보

웹캠 모드에서만 카메라를 엽니다. 게임은 영상과 관절 좌표를 **내 컴퓨터 메모리에서만** 처리합니다. 파일로 저장하거나 외부로 전송하지 않습니다. 한 판이 끝나거나 첫 화면으로 돌아가면 카메라를 닫습니다.

Windows 실행용 ZIP은 게임을 열기 전에 GitHub에 공개 릴리즈 정보를 요청합니다. 새 ZIP은 업데이트에 동의할 때만 다운로드합니다. 이 과정에서 카메라나 경기 데이터는 사용하지 않습니다.

<details>
<summary><strong>카메라가 열리지 않거나 스윙이 끊길 때</strong></summary>

- **화면이 검다면** 카메라를 쓰는 다른 앱을 닫고 준비 화면에서 `C`로 장치를 바꿔 보세요. Windows에서는 데스크톱 앱의 카메라 권한, macOS에서는 게임을 실행한 앱의 카메라 권한을 확인하세요.
- **다른 사람이 잡힌다면** 타자 한 명만 화면 중앙에 서세요. 어깨, 골반, 모은 두 손이 함께 보이면 좋습니다.
- **테이프가 자꾸 사라진다면** 조명을 밝게 하고 배트 끝이 화면 안에 들어오도록 스윙을 줄여 보세요. 배경과 옷에 비슷한 분홍색이 있으면 다른 곳을 추적할 수 있습니다.
- **투구가 멈췄다면** 카메라에 다시 자세를 보여 주세요. 진행 중 인식이 0.5초 넘게 끊기면 같은 공을 다시 던집니다.

</details>

## 개발 노트

[sharon-game](https://github.com/Nampard/sharon-game)에서 사용한 사람 인식 기술을 한 명의 타자에 맞췄습니다. 웹캠이 스윙을 찍은 두 프레임 사이에 공이 지나가도, 타점이 공의 가로 좌표를 통과한 시각과 높이를 보간해 판정합니다.

| 궁금한 점 | 코드와 결정 기록 |
|---|---|
| 웹캠에서 타점을 어떻게 찾나요? | [vision.py](vision.py) · [기기 내 관절 추적](docs/adr/0002-local-pose.md) |
| 스윙 한 번을 어떻게 판정하나요? | [batting.py](batting.py) · [10구 진행](docs/adr/0004-round.md) · [스위트 스팟](docs/adr/0008-sweet-spot.md) |
| 투수가 공을 던지는 동작은 어떻게 만들었나요? | [투구폼 확대 보기](docs/pitcher.gif) · [pitcher.py](pitcher.py) · [릴리스와 동작 분리](docs/adr/0011-pitching-motion.md) |
| 픽셀 구장과 한글 로고는 어떻게 그렸나요? | [stadium.py](stadium.py) · [title_art.py](title_art.py) · [screen.py](screen.py) |
| 입력과 경기 흐름은 어디서 관리하나요? | [game.py](game.py) · [테스트](tests/test_game.py) |
| Windows에서 새 버전을 어떻게 받나요? | [실행기](launcher.py) · [업데이트 검사](updater.py) · [설치와 복구 방식](docs/adr/0012-windows-update.md) |

<details>
<summary><strong>테스트와 Windows 실행용 ZIP 만들기</strong></summary>

가상 환경을 활성화한 뒤 프로젝트 폴더에서 실행합니다. Windows PowerShell은 `.\.venv\Scripts\Activate.ps1`, macOS는 `source .venv/bin/activate`를 사용합니다.

```sh
python -m pip install pytest
python -m pytest -q
python tools/windows_zip.py
```

[빌드 도구](tools/windows_zip.py)는 Windows x64용 Python과 고정 버전 패키지를 내려받아 SHA-256을 확인하고 `dist/Yaalmot-Windows-x64.zip`을 만듭니다. 압축본 무결성 검사와 실제 Windows 웹캠 동작 확인은 별개의 검증입니다.

배포할 때는 빌드 전에 [VERSION](VERSION)에 정식 태그와 같은 값(`v숫자.숫자.숫자`)을 적고 그 커밋에 태그를 붙이세요. ZIP 이름을 유지하고 GitHub 최신 정식 릴리즈에 첨부해야 기존 실행기가 찾을 수 있습니다.

</details>

<details>
<summary><strong>모델 출처와 라이선스</strong></summary>

- [YOLO11n-pose 원본 가중치](https://github.com/Nampard/sharon-game/blob/65dddd920b39e82c42e8e27356a832555c48151b/assets/models/yolo11n-pose.pt)를 416×416 ONNX로 변환한 [pose.onnx](assets/pose.onnx)를 사용합니다. Ultralytics 모델의 [AGPL-3.0 전문](assets/AGPL-3.0.txt)을 포함합니다.
- 모델을 다시 변환할 때는 별도 개발 환경에 `ultralytics==8.4.218`과 `onnx==1.17.0`을 설치하고 `python tools/export_model.py 원본경로/yolo11n-pose.pt`를 실행하세요. 게임을 실행할 때는 변환할 필요가 없습니다.
- Windows 실행용 ZIP에는 Python 3.12.10, NumPy 2.2.6, OpenCV Python 4.12.0.88, [pygame-ce 2.5.6](https://github.com/pygame-community/pygame-ce/tree/2.5.6)이 포함됩니다. 각 구성 요소의 라이선스는 압축본의 `runtime` 폴더와 [LGPL-2.1 전문](assets/LGPL-2.1.txt)에서 확인할 수 있습니다.

</details>

---

<p align="center">
  <a href="docs/adr/README.md">아키텍처 결정 기록</a> ·
  <a href="AGENTS.md">작업 원칙</a> ·
  <a href="https://github.com/Nampard/yaalmot/issues">문제 제보</a>
</p>
