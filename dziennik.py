"""Zapis rozmów, ocen i zgłoszeń (logi) z maskowaniem danych osobowych.

Wymagania RODO z PRD: e-maile i numery telefonów są maskowane, wpisy starsze niż
`przechowywanie_logow_dni` (konfiguracja.json, domyślnie 30) są usuwane.
Klucz API nigdy nie trafia do logów. Tylko biblioteka standardowa.
"""
import json
import re
import threading
import time
from pathlib import Path

LOGI = Path(__file__).parent / "logi"
_BLOKADA = threading.Lock()


def maskuj(tekst):
    """Usuwa dane osobowe z zapisów rozmów (wymóg RODO przy testach)."""
    tekst = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "[e-mail]", str(tekst))
    tekst = re.sub(r"(?<!\d)(\+?\d[\d \-]{7,}\d)(?!\d)", "[numer]", tekst)
    return tekst


def teraz():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def zapisz_log(plik, wpis):
    with _BLOKADA:
        LOGI.mkdir(exist_ok=True)
        with open(LOGI / plik, "a", encoding="utf-8") as f:
            f.write(json.dumps(wpis, ensure_ascii=False) + "\n")


def wyczysc_stare_logi(dni):
    """Usuwa z logów wpisy starsze niż `dni` dni (wymaganie NFR-SEC: ograniczony czas przechowywania rozmów)."""
    if not LOGI.exists():
        return 0
    granica = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(time.time() - dni * 86400))
    usuniete = 0
    with _BLOKADA:
        for plik in LOGI.glob("*.jsonl"):
            zostaja = []
            for linia in plik.read_text(encoding="utf-8").splitlines():
                try:
                    stary = json.loads(linia).get("czas", granica) < granica
                except (ValueError, AttributeError):
                    stary = False
                if stary:
                    usuniete += 1
                else:
                    zostaja.append(linia)
            plik.write_text("".join(l + "\n" for l in zostaja), encoding="utf-8")
    return usuniete
