# ADR-0010 · Windows 실행용 ZIP을 GitHub Releases로 배포

- 날짜 2026-12-15
- 상태 채택
- 후속 결정 [ADR-0012 · Windows에서 정식 릴리즈를 확인하고 설치](0012-windows-update.md)
- 관련 결정 [ADR-0001 · 실행 환경](0001-runtime.md)과 [ADR-0009 · 파일 이름](0009-title.md)

## 배경

사용자가 GitHub README에서 Windows 실행용 ZIP을 바로 받을 수 있도록 요청했다. GitHub가 자동으로 만드는 소스 ZIP에는 Windows 실행 환경이 없다.

## 대안

실행용 ZIP을 Git에 직접 넣으면 배포할 때마다 저장소 이력에 큰 바이너리가 쌓인다. 버전별 다운로드 주소를 README에 고정하면 새 버전마다 링크를 수정해야 한다.

## 결정과 근거

[빌드 도구](../../tools/windows_zip.py)로 만든 `Yaalmot-Windows-x64.zip`을 해당 커밋의 GitHub Release에 첨부한다. 첫 버전은 `v0.1.0`으로 정한다. [README](../../README.md)는 [최신 릴리즈의 실행용 ZIP](https://github.com/Nampard/yaalmot/releases/latest/download/Yaalmot-Windows-x64.zip)에 연결하고 소스 설치 절차를 구분한다.

## 영향과 한계

최신 릴리즈로 지정할 버전에는 항상 같은 이름의 ZIP을 올려야 한다. 이전 빌드는 [릴리즈 목록](https://github.com/Nampard/yaalmot/releases)에서 찾을 수 있다.

## 검증

배포 전에 테스트와 ZIP 무결성 검사를 실행한다. 게시 후 README 링크로 로그인 없이 내려받아 로컬 빌드와 SHA-256을 비교하고 릴리즈 태그가 배포 커밋을 가리키는지 확인한다. 실제 Windows 기기에서 웹캠으로 플레이하는 검증은 별도로 수행한다.
