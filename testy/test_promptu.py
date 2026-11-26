"""Test samego promptu A i B do „Pracowni promptu systemowego”.

Każde z 10 pytań trafia do modelu w nowej rozmowie, z pełnym promptem (cały katalog w zatwierdzonych informacjach),
na tym samym modelu i z tymi samymi ustawieniami. Odpowiedzi trafiają do pliku pracowni, który wczytujecie
na stronie przyciskiem „Wczytaj plik JSON”. Ocenę („lepiej dla persony”, „różnica dotyczyła”) robicie sami na stronie.

Uruchomienie (z folderu doradca_gier):
    Windows (PowerShell):  $env:DORADCA_KLUCZ="twój_klucz"; python testy/test_promptu.py
    macOS / Linux:         DORADCA_KLUCZ="twój_klucz" python testy/test_promptu.py

Darmowy plan Groq ma limit 8 tys. tokenów na minutę, a prompt ma ok. 6 tys., dlatego między pytaniami
jest przerwa ok. minuty. Cały test (20 odpowiedzi) trwa ok. 20 minut.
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
    plik = KATALOG / "testy" / "pracownia_promptu_Jakuby.json"
    stan = json.loads(plik.read_text(encoding="utf-8"))
    prompty = {w: (KATALOG / "prompty" / f"prompt_{w}_pelny_do_testu.md").read_text(encoding="utf-8") for w in "AB"}
    for wersja, pole in (("A", "a"), ("B", "b")):
        for i, pyt in enumerate(stan["test"]["pytania"], 1):
            if pyt.get(pole):
                continue  # już jest odpowiedź (np. po przerwanym teście)
            for proba in range(3):
                try:
                    pyt[pole] = czat(url, klucz, model, [{"role": "system", "content": prompty[wersja]},
                                                         {"role": "user", "content": pyt["q"]}], temperatura=0.5, max_tokenow=500)
                    break
                except LLMError as e:
                    if e.rodzaj == "limit" and proba < 2:
                        print("  limit zapytań, czekam minutę…")
                        time.sleep(65)
                        continue
                    pyt[pole] = f"[BŁĄD: {e.rodzaj} {e.szczegoly[:150]}]"
                    break
            print(f"[{wersja}] {i:>2}. {pyt['q'][:45]:<45} → {pyt[pole][:70]}")
            plik.write_text(json.dumps(stan, ensure_ascii=False, indent=1), encoding="utf-8")
            time.sleep(a.przerwa)
    stan["v"]["A"]["ust"]["model"] = stan["v"]["B"]["ust"]["model"] = model
    plik.write_text(json.dumps(stan, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nGotowe. Wczytaj {plik.name} na stronie pracowni (zakładka „Kreator”, przycisk „Wczytaj plik JSON”), "
          "a potem oceń odpowiedzi w zakładce „Test i wnioski”.")


if __name__ == "__main__":
    main()
