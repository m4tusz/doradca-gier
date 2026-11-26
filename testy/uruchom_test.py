"""Test wersji A i B promptu na 10 pytaniach (Pracownia promptu systemowego).

Uruchomienie (z folderu doradca_gier):
    Windows (PowerShell):  $env:DORADCA_KLUCZ="twój_klucz"; python testy/uruchom_test.py
    macOS / Linux:         DORADCA_KLUCZ="twój_klucz" python testy/uruchom_test.py

Każde pytanie trafia do nowej rozmowy, w obu wersjach na tym samym modelu i z tymi samymi ustawieniami.
Wynik: testy/wyniki_testu.csv (otwiera się w Excelu). Kolumny „lepsza” i „uwagi” wypełniacie sami.
"""
import argparse
import csv
import json
import os
import sys
import time
from pathlib import Path

KATALOG = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KATALOG))
import chatbot  # noqa: E402

KONFIG = json.loads((KATALOG / "konfiguracja.json").read_text(encoding="utf-8"))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--dostawca", default=KONFIG["domyslny_dostawca"], choices=list(KONFIG["dostawcy"]))
    p.add_argument("--model", default=None)
    p.add_argument("--przerwa", type=float, default=6, help="sekundy przerwy między pytaniami (limity darmowego planu)")
    a = p.parse_args()
    klucz = os.environ.get("DORADCA_KLUCZ", "").strip()
    if not klucz:
        sys.exit("Ustaw klucz w zmiennej DORADCA_KLUCZ (instrukcja na początku pliku).")
    d = KONFIG["dostawcy"][a.dostawca]
    model = a.model or d["model"]
    if not model:
        sys.exit("Podaj model parametrem --model.")
    pytania = json.loads((KATALOG / "testy" / "pytania_testowe.json").read_text(encoding="utf-8"))["pytania"]
    wyniki = {p["nr"]: dict(p) for p in pytania}
    for wersja in "AB":
        for p in pytania:
            ust = {"url": os.environ.get("DORADCA_API_URL", d["url"]), "klucz": klucz, "model": model, "model_nlu": d.get("model_nlu", ""), "wersja": wersja}
            w = chatbot.odpowiedz(chatbot.nowy_stan(), p["pytanie"], ust)
            wyniki[p["nr"]][f"odpowiedz_{wersja}"] = w["tekst"]
            wyniki[p["nr"]][f"intencja_{wersja}"] = w["intencja"]
            wyniki[p["nr"]][f"walidacja_{wersja}"] = w.get("walidacja") or ""
            print(f"[{wersja}] {p['nr']:>2}. {p['pytanie'][:50]:<50} → {w['intencja']}")
            time.sleep(a.przerwa)
    plik = KATALOG / "testy" / "wyniki_testu.csv"
    pola = ["nr", "typ", "pytanie", "oczekiwane", "odpowiedz_A", "odpowiedz_B", "intencja_A", "intencja_B",
            "walidacja_A", "walidacja_B", "lepsza", "uwagi"]
    with open(plik, "w", encoding="utf-8-sig", newline="") as f:
        z = csv.DictWriter(f, fieldnames=pola, delimiter=";", extrasaction="ignore")
        z.writeheader()
        for nr in sorted(wyniki):
            z.writerow({**{k: "" for k in pola}, **wyniki[nr]})
    print(f"\nZapisano: {plik}  (model: {model})")


if __name__ == "__main__":
    main()
