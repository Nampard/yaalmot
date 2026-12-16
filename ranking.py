"""Local scoreboard and keyboard-independent Hangul input."""

import json
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

MODES = ("손목", "폼 배트", "마우스")
LIMIT = 10
MAX_NAME = 10


def score_path():
    if sys.platform == "win32":
        root = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData/Local"))
    elif sys.platform == "darwin":
        root = Path.home() / "Library/Application Support"
    else:
        root = Path.home() / ".local/share"
    return root / "Yaalmot" / "scores.json"


def valid_score(row):
    return (
        isinstance(row, dict)
        and isinstance(row.get("name"), str)
        and 0 < len(row["name"]) <= MAX_NAME
        and row["name"].isprintable()
        and row["name"].strip()
        and row.get("mode") in MODES
        and type(row.get("score")) is int
        and 0 <= row["score"] <= 5000
    )


def read_scores(path):
    try:
        rows = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    if not isinstance(rows, list) or len(rows) > LIMIT or not all(map(valid_score, rows)):
        raise ValueError("Invalid scoreboard")
    return sorted(rows, key=lambda row: -row["score"])


def register(path, mode, name, score):
    rows = read_scores(path)
    record = {"name": name, "mode": mode, "score": score}
    if not valid_score(record):
        raise ValueError("Invalid score")
    rank = sum(row["score"] >= score for row in rows)
    if rank < LIMIT:
        rows.insert(rank, record)
        del rows[LIMIT:]
        path.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=path.parent) as folder:
            temp = Path(folder) / "scores.json"
            temp.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
            temp.replace(path)
    return rows, rank


INITIAL = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ"
VOWEL = "ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ"
FINAL = " ㄱㄲㄳㄴㄵㄶㄷㄹㄺㄻㄼㄽㄾㄿㅀㅁㅂㅄㅅㅆㅇㅈㅊㅋㅌㅍㅎ"
PAIRS = dict(
    zip(
        [
            "ㅗㅏ",
            "ㅗㅐ",
            "ㅗㅣ",
            "ㅜㅓ",
            "ㅜㅔ",
            "ㅜㅣ",
            "ㅡㅣ",
            "ㄱㅅ",
            "ㄴㅈ",
            "ㄴㅎ",
            "ㄹㄱ",
            "ㄹㅁ",
            "ㄹㅂ",
            "ㄹㅅ",
            "ㄹㅌ",
            "ㄹㅍ",
            "ㄹㅎ",
            "ㅂㅅ",
        ],
        "ㅘㅙㅚㅝㅞㅟㅢㄳㄵㄶㄺㄻㄼㄽㄾㄿㅀㅄ",
        strict=True,
    )
)


def compose(raw):
    # Reparse the short key sequence so deletion and a final becoming an initial work alike.
    result = ""
    i = 0
    while i < len(raw):
        first = raw[i]
        i += 1
        if first not in INITIAL or i == len(raw) or raw[i] not in VOWEL:
            result += first
            continue
        vowel = PAIRS.get(raw[i : i + 2], raw[i])
        i += 2 if raw[i : i + 2] in PAIRS else 1
        final = " "
        if i < len(raw) and raw[i] in FINAL[1:] and (i + 1 == len(raw) or raw[i + 1] not in VOWEL):
            final = raw[i]
            i += 1
            if (
                i < len(raw)
                and final + raw[i] in PAIRS
                and (i + 1 == len(raw) or raw[i + 1] not in VOWEL)
            ):
                final = PAIRS[final + raw[i]]
                i += 1
        result += chr(
            0xAC00 + (INITIAL.index(first) * 21 + VOWEL.index(vowel)) * 28 + FINAL.index(final)
        )
    return result


class NameInput:
    def __init__(self):
        self.raw = ""
        self.pending = ""
        self.korean = True
        self.shift = False

    @property
    def name(self):
        return compose(self.raw)

    def press(self, key):
        if key == "지우기":
            self.raw = self.raw[:-1]
        elif key == "한/영":
            self.korean = not self.korean
            self.shift = False
        elif key == "Shift":
            self.shift = not self.shift
        else:
            for char in key:
                if (char.isalnum() or char in " _-") and len(compose(self.raw + char)) <= MAX_NAME:
                    self.raw += char
            self.shift = False
