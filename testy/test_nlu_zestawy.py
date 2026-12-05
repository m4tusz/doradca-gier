"""Test rozpoznawania intencji prawdziwym modelem (US_015 i US_021: co najmniej 18 na 20).

Uruchamia tylko zespół, własnym kluczem Groq (klucz nie trafia do żadnego pliku):

    read -rs DORADCA_KLUCZ && export DORADCA_KLUCZ    # wklej klucz i naciśnij Enter (nic się nie wyświetli)
    python testy/test_nlu_zestawy.py                  # oba zestawy
    python testy/test_nlu_zestawy.py --zestaw czlowiek

Każda wiadomość idzie do modelu rozpoznającego (prompty/nlu.md, model_nlu z konfiguracja.json) tak jak w aplikacji,
jako pierwsza wiadomość rozmowy. Wynik zapisuje się do testy/wyniki_nlu_zestawy.json (data, model, intencja każdej
wiadomości). Darmowy plan Groq ma 8 tys. tokenów na minutę, więc między zapytaniami jest przerwa: 40 wiadomości
to ok. 15 minut.
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

KATALOG = Path(__file__).resolve().parent
sys.path.insert(0, str(KATALOG.parent))

import chatbot  # noqa: E402
from llm import LLMError  # noqa: E402

PRZERWA_S = 20


def rozpoznaj(wiadomosc, ust):
    for proba in range(5):
        try:
            return chatbot._nlu(chatbot.nowy_stan(), wiadomosc, ust)
        except LLMError as e:
            if e.rodzaj != "limit" or proba == 4:
                raise
            czekaj = min(max(e.czekaj or 30, 5), 120)
            print(f"   limit zapytań, czekam {czekaj:.0f} s…", flush=True)
            time.sleep(czekaj + 1)


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--zestaw", help="nazwa zestawu z zestawy_nlu.json (domyślnie wszystkie)")
    p.add_argument("--przerwa", type=float, default=PRZERWA_S, help="sekundy przerwy między zapytaniami")
    p.add_argument("--bez-zapisu", action="store_true", help="nie zapisuj wyniku (np. próba na fałszywym serwerze)")
    a = p.parse_args()
    klucz = os.environ.get("DORADCA_KLUCZ", "").strip()
    if not klucz:
        sys.exit("Brak klucza. Wpisz: read -rs DORADCA_KLUCZ && export DORADCA_KLUCZ")
    konf = json.loads((KATALOG.parent / "konfiguracja.json").read_text(encoding="utf-8"))["dostawcy"]["groq"]
    ust = {"url": os.environ.get("DORADCA_API_URL") or konf["url"], "klucz": klucz, "model": konf["model"], "model_nlu": konf["model_nlu"]}
    dane = json.loads((KATALOG / "zestawy_nlu.json").read_text(encoding="utf-8"))["zestawy"]
    nazwy = [a.zestaw] if a.zestaw else list(dane)

    plik = KATALOG / "wyniki_nlu_zestawy.json"
    wyniki = json.loads(plik.read_text(encoding="utf-8")) if plik.exists() else {"uruchomienia": []}
    for nazwa in nazwy:
        z = dane[nazwa]
        print(f"\n== {nazwa}: {z['wymaganie']}", flush=True)
        wiersze, trafione = [], 0
        for i, w in enumerate(z["wiadomosci"], 1):
            if i > 1:
                time.sleep(a.przerwa)
            nlu = rozpoznaj(w, ust)
            intencja = nlu["intencja"] if nlu else None
            ok = intencja in z["akceptowane"]
            trafione += ok
            print(f"{i:2}. {'OK ' if ok else 'ŹLE'} {intencja or '(niezrozumiane)':20} {w}", flush=True)
            wiersze.append({"wiadomosc": w, "intencja": intencja, "pewnosc": (nlu or {}).get("pewnosc"), "ok": ok})
        zaliczone = trafione >= z["prog"]
        print(f"Wynik: {trafione}/{len(z['wiadomosci'])} (próg {z['prog']}): {'ZALICZONE' if zaliczone else 'NIEZALICZONE'}")
        wyniki["uruchomienia"].append({"data": time.strftime("%Y-%m-%d %H:%M"), "zestaw": nazwa, "model": konf["model_nlu"],
                                       "wynik": f"{trafione}/{len(z['wiadomosci'])}", "prog": z["prog"],
                                       "zaliczone": zaliczone, "wiadomosci": wiersze})
        if not a.bez_zapisu:
            plik.write_text(json.dumps(wyniki, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\nBez zapisu." if a.bez_zapisu else f"\nZapisano: {plik}")


if __name__ == "__main__":
    main()
