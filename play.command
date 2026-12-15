#!/bin/zsh
cd -- "${0:A:h}" || exit 1
if [[ ! -x .venv/bin/python ]]; then
  print "이 폴더에 Python 실행 환경이 없습니다. README.md의 개발용 실행 안내를 확인하세요."
  read -r "?Enter를 누르면 종료합니다. "
  exit 1
fi
.venv/bin/python game.py || read -r "?게임이 중단되었습니다. 위 오류를 확인한 뒤 Enter를 누르세요. "
