# ADR-0001 · Windows 배포와 Mac 개발 환경

- 날짜 2026-12-15
- 상태 일부 대체 · 소급 기록 · [ADR-0012](0012-windows-update.md)에서 Windows 실행 전 동의한 업데이트 다운로드만 예외로 추가
- 후속 결정 [ADR-0010 · Windows 실행용 ZIP 배포](0010-windows-releases.md)

## 배경
Windows에서 쉽게 실행하고 개발 중인 Mac에서도 같은 게임을 확인해야 한다.

## 대안
기존 게임처럼 첫 실행 때 Python 환경을 설치하면 배포 파일은 작아지지만 인터넷과 설치 대기가 필요하다.

## 결정과 근거
Python 3.12, pygame-ce, NumPy, OpenCV로 코드를 공유한다. Windows x64는 임베디드 Python과 고정 버전 휠을 해시 확인 후 ZIP에 넣어 play.bat으로 실행한다. Mac은 로컬 가상 환경과 play.command를 사용한다.

## 영향과 한계
압축본은 커지지만 실행 중 모델이나 패키지를 받지 않는다. Mac 실행 파일은 이 프로젝트에 준비된 가상 환경을 사용한다.

## 검증
[빌드 도구](../../tools/windows_zip.py)의 해시, ZIP 무결성, 필수 파일 검사를 실행한다. Windows PC에서의 카메라 권한과 장치 연결은 별도 실기 검증 대상이다.
