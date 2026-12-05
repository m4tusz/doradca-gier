"""Raport z logów rozmów i ocen: dane do docs/METRYKI.md (NFR-PERF-002, NFR-REL-002, US_027, US_023).

    python testy/raport_logow.py            # tylko rozmowy z prawdziwym modelem (pole serwer = dostawca)
    python testy/raport_logow.py --wszystko # także rozmowy na fałszywym serwerze (do sprawdzenia skryptu)

Liczy z plików logi/rozmowy.jsonl i logi/oceny.jsonl:
- P50, P95 i P99 czasu odpowiedzi (czas_ms, od wysłania wiadomości do gotowej odpowiedzi),
- ile odpowiedzi poprawił walidator i ile zastąpiła odpowiedź awaryjna (tytuł spoza katalogu nie trafia do rozmówcy),
- ile razy pojawiło się „Jeszcze chwilę…” i ile było błędów modelu,
- odsetek ocen 4–5 wśród rozmów z oceną oraz liczbę rozmów bez oceny (US_027),
- niezamaskowane e-maile i numery telefonów (US_023: ma być 0).
Wpisy sprzed dodania pola „serwer” (5.12.2026) są pomijane bez --wszystko, bo nie wiadomo, czy pochodzą z atrapy.
"""
import argparse
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import dziennik  # noqa: E402

DANE_OSOBOWE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+|(?<!\d)\+?\d[\d \-]{7,}\d(?!\d)")


def wczytaj(nazwa):
    plik = dziennik.LOGI / nazwa
    if not plik.exists():
        return []
    return [json.loads(l) for l in plik.read_text(encoding="utf-8").splitlines() if l.strip()]


def percentyl(wartosci, p):
    """Percentyl metodą najbliższego rangą (nearest-rank)."""
    w = sorted(wartosci)
    return w[max(0, math.ceil(p / 100 * len(w)) - 1)]


def main():
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("--wszystko", action="store_true", help="licz także rozmowy na fałszywym serwerze")
    arg = a.parse_args()
    rozmowy = [r for r in wczytaj("rozmowy.jsonl") if arg.wszystko or r.get("serwer") == "dostawca"]
    oceny = wczytaj("oceny.jsonl")
    print(f"Źródło: {dziennik.LOGI} ({'wszystkie wpisy' if arg.wszystko else 'tylko prawdziwy model'})")
    if rozmowy:
        print(f"Okres: {min(r['czas'] for r in rozmowy)} – {max(r['czas'] for r in rozmowy)}")
    print(f"Wiadomości: {len(rozmowy)}, sesji: {len({r['sesja'] for r in rozmowy})}")

    czasy = [r["czas_ms"] for r in rozmowy if isinstance(r.get("czas_ms"), (int, float))]
    if czasy:
        print(f"\nCzas odpowiedzi (NFR-PERF-002: P95 ≤ 10 s, P99 ≤ 20 s), n = {len(czasy)}:")
        for p in (50, 95, 99):
            print(f"  P{p}: {percentyl(czasy, p) / 1000:.1f} s")
    walidacja = [r.get("walidacja") for r in rozmowy if r.get("walidacja")]
    if walidacja:
        print(f"\nWalidator (NFR-REL-002): odpowiedzi z tytułami sprawdzone: {len(walidacja)}, "
              f"poprawione przez model: {walidacja.count('poprawiona')}, odpowiedź awaryjna: {walidacja.count('awaryjna')}")
    bledy = [r for r in rozmowy if str(r.get("intencja") or "").startswith("blad_")]
    print(f"„Jeszcze chwilę…”: {sum(1 for r in rozmowy if r.get('czekano_dluzej'))}, błędy modelu: {len(bledy)}"
          + (f" ({', '.join(sorted({r['intencja'] for r in bledy}))})" if bledy else ""))

    sesje = {r["sesja"] for r in rozmowy if r.get("propozycje")}
    ocenione = {}
    for o in oceny:
        if o.get("sesja") in sesje or arg.wszystko:
            ocenione[o["sesja"]] = o["ocena"]  # ostatnia ocena w sesji
    if sesje or ocenione:
        dobre = sum(1 for v in ocenione.values() if v >= 4)
        proc = f"{100 * dobre / len(ocenione):.0f}%" if ocenione else "brak ocen"
        print(f"\nOceny (US_027): rozmów z propozycjami: {len(sesje)}, z oceną: {len(ocenione)}, "
              f"oceny 4–5: {dobre} ({proc}), bez oceny: {len(sesje - set(ocenione))}")

    wycieki = 0
    for nazwa in ("rozmowy.jsonl", "oceny.jsonl", "zgloszenia.jsonl"):
        for wpis in wczytaj(nazwa):
            wpis.pop("czas", None)
            wycieki += bool(DANE_OSOBOWE.search(json.dumps(wpis, ensure_ascii=False)))
    print(f"\nWpisy z niezamaskowanym e-mailem albo numerem (US_023, cel 0): {wycieki}")


if __name__ == "__main__":
    main()
