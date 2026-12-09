"""Wersja kodu zapisywana przy każdym wyniku testu z modelem (powtarzalność, ER 4.5).

Zwraca skrócony numer commitu, np. „65986fc”. Jeśli w śledzonych plikach są niezapisane zmiany, dopisuje „+zmiany”:
taki wynik nie odpowiada dokładnie żadnemu commitowi. Wersję liczymy na początku uruchomienia, zanim skrypt zacznie
zapisywać plik z wynikami.
"""
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def _git(*argumenty):
    return subprocess.run(["git", *argumenty], cwd=REPO, capture_output=True, text=True, timeout=10).stdout.strip()


def wersja_kodu():
    try:
        numer = _git("rev-parse", "--short", "HEAD")
        zmiany = _git("status", "--porcelain", "--untracked-files=no")
    except (OSError, subprocess.SubprocessError):
        return None
    if not numer:
        return None
    return numer + ("+zmiany" if zmiany else "")
