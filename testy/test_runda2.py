"""Druga runda „Pracowni promptu systemowego”: wersja A2 i pytanie o emotikony.

Robi dwie rzeczy, na tym samym modelu i z tymi samymi ustawieniami co pierwsza runda:
1. W pliku pierwszej rundy (pracownia_promptu_Jakuby.json) dopisuje odpowiedzi A i B na pytanie 11
   „dzięki, super polecenie!”, zadane po odpowiedzi na pytanie 1. Tak sprawdzicie hipotezę o emotikonach w wersji B.
2. W pliku drugiej rundy (pracownia_promptu_Jakuby_A2.json) kolumna A to odpowiedzi wersji A z pierwszej rundy,
   a kolumna B to nowa wersja A2. Skrypt zadaje wersji A2 te same 11 pytań.

Uruchomienie (z folderu doradca_gier):
    macOS / Linux:         DORADCA_KLUCZ="twój_klucz" python testy/test_runda2.py
    Windows (PowerShell):  $env:DORADCA_KLUCZ="twój_klucz"; python testy/test_runda2.py

13 odpowiedzi, między nimi przerwa ok. minuty (limit darmowego Groq), razem ok. 15 minut.
Przerwany test można uruchomić ponownie: pytania z odpowiedzią są pomijane.
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

KATALOG = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KATALOG))
from llm import LLMError, czat  # noqa: E402

KONFIG = json.loads((KATALOG / "konfiguracja.json").read_text(encoding="utf-8"))
TESTY = KATALOG / "testy"
PROMPTY = KATALOG / "prompty"
Q11 = "dzięki, super polecenie!"


def wiadomosci(prompt, stan, i, pole):
    """Pytanie 11 to luźna wymiana po odpowiedzi na pytanie 1, więc dostaje tę rozmowę jako historię."""
    p = stan["test"]["pytania"]
    if i == 10:
        return [{"role": "system", "content": prompt}, {"role": "user", "content": p[0]["q"]},
                {"role": "assistant", "content": p[0][pole]}, {"role": "user", "content": Q11}]
    return [{"role": "system", "content": prompt}, {"role": "user", "content": p[i]["q"]}]


def zapytaj(url, klucz, model, msgs):
    for proba in range(3):
        try:
            return czat(url, klucz, model, msgs, temperatura=0.5, max_tokenow=500)
        except LLMError as e:
            if e.rodzaj == "limit" and proba < 2:
                print("  limit zapytań, czekam minutę…")
                time.sleep(65)
                continue
            if "too large" in e.szczegoly.lower():
                print("  prompt jest za duży na limit darmowego klucza (8 tys. tokenów na minutę).")
            return f"[BŁĄD: {e.rodzaj} {e.szczegoly[:150]}]"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--dostawca", default=KONFIG["domyslny_dostawca"], choices=list(KONFIG["dostawcy"]))
    p.add_argument("--model", default=None)
    p.add_argument("--przerwa", type=float, default=62, help="sekundy przerwy między pytaniami")
    a = p.parse_args()
    klucz = os.environ.get("DORADCA_KLUCZ", "").strip()
    if not klucz:
        sys.exit("Ustaw klucz w zmiennej DORADCA_KLUCZ (instrukcja na początku pliku).")
    d = KONFIG["dostawcy"][a.dostawca]
    url, model = os.environ.get("DORADCA_API_URL", d["url"]), a.model or d["model"]

    plik1, plik2 = TESTY / "pracownia_promptu_Jakuby.json", TESTY / "pracownia_promptu_Jakuby_A2.json"
    r1, r2 = (json.loads(f.read_text(encoding="utf-8")) for f in (plik1, plik2))
    zapisz = lambda: [f.write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8") for f, s in ((plik1, r1), (plik2, r2))]
    pr = {w: (PROMPTY / f"prompt_{w}_pelny_do_testu.md").read_text(encoding="utf-8") for w in ("A", "B", "A2")}

    zadania = [(r1, "A", "a", 10), (r1, "B", "b", 10)] + [(r2, "A2", "b", i) for i in range(len(r2["test"]["pytania"]))]
    for stan, wersja, pole, i in zadania:
        pyt = stan["test"]["pytania"][i]
        if stan is r2:  # kolumna A drugiej rundy = wersja A z pierwszej rundy
            for j, q in enumerate(r1["test"]["pytania"]):
                r2["test"]["pytania"][j]["a"] = q["a"]
        if pyt.get(pole) and not pyt[pole].startswith("[BŁĄD"):
            continue
        pyt[pole] = zapytaj(url, klucz, model, wiadomosci(pr[wersja], stan, i, pole))
        print(f"[{wersja:>2}] {i + 1:>2}. {pyt['q'][:45]:<45} → {pyt[pole][:70]}")
        zapisz()
        time.sleep(a.przerwa)
    for j, q in enumerate(r1["test"]["pytania"]):
        r2["test"]["pytania"][j]["a"] = q["a"]
    r2["v"]["A"]["ust"]["model"] = r2["v"]["B"]["ust"]["model"] = model
    zapisz()
    print(f"\nGotowe. Odpowiedzi są w plikach {plik1.name} i {plik2.name}. Wyślijcie oba do oceny "
          "albo wczytajcie je na stronie pracowni (zakładka „Kreator”, przycisk „Wczytaj plik JSON”).")


if __name__ == "__main__":
    main()
