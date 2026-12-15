"""Test rozpoznawania intencji prawdziwym modelem (US_015 i US_021: co najmniej 18 na 20).

Wymaga klucza Groq w zmiennej DORADCA_KLUCZ (skrypt go nie zapisuje):

    read -rs DORADCA_KLUCZ && export DORADCA_KLUCZ    # wklej klucz i naciśnij Enter (nic się nie wyświetli)
    python testy/test_nlu_zestawy.py                  # oba zestawy
    python testy/test_nlu_zestawy.py --zestaw czlowiek
    python testy/test_nlu_zestawy.py --zestaw czlowiek --powtorzenia 2   # kolejne przebiegi tego samego zestawu
    python testy/test_nlu_zestawy.py --podsumuj       # bez klucza: wszystkie zapisane przebiegi i niestałe wiadomości

Model nie zawsze odpowiada tak samo, dlatego każdy zestaw przepuszczamy co najmniej 3 razy (w różne dni albo
z --powtorzenia) i podajemy wynik każdego przebiegu. Przy każdym wyniku zapisuje się numer wersji kodu (commit).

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
from wersja import wersja_kodu  # noqa: E402

PRZERWA_S = 20


class DziennyLimit(Exception):
    pass


def rozpoznaj(wiadomosc, ust):
    for proba in range(5):
        try:
            return chatbot._nlu(chatbot.nowy_stan(), wiadomosc, ust)
        except LLMError as e:
            if e.rodzaj != "limit":
                raise
            if proba == 4 or "per day" in str(e) or (e.czekaj or 0) >= 300:
                raise DziennyLimit(f"ok. {round(e.czekaj / 60)} min" if e.czekaj else "później") from None
            czekaj = min(max(e.czekaj or 30, 5), 120)
            print(f"   limit zapytań, czekam {czekaj:.0f} s…", flush=True)
            time.sleep(czekaj + 1)


def podsumuj(wyniki, nazwy):
    """Wszystkie uruchomienia z pliku, po zestawach: wynik każdego i wiadomości, które raz przechodzą, a raz nie."""
    for nazwa in nazwy:
        serie = [u for u in wyniki["uruchomienia"] if u["zestaw"] == nazwa]
        if not serie:
            continue
        print(f"\n== {nazwa}: {len(serie)} uruchomień")
        for u in serie:
            print(f"   {u['data']}  {u['model']}  wersja {u.get('wersja_kodu') or '(nie zapisano)'}: {u['wynik']}")
        trafienia = {}
        for u in serie:
            for w in u["wiadomosci"]:
                trafienia.setdefault(w["wiadomosc"], []).append(w["ok"])
        niestale = [(w, oki) for w, oki in trafienia.items() if 0 < sum(oki) < len(oki)]
        zawsze_zle = [w for w, oki in trafienia.items() if not any(oki)]
        print(f"   Wiadomości z różnym wynikiem w różnych uruchomieniach: {len(niestale)}")
        for w, oki in niestale:
            print(f"      {sum(oki)}/{len(oki)} OK  {w}")
        print(f"   Wiadomości zawsze źle rozpoznane: {len(zawsze_zle)}")
        for w in zawsze_zle:
            print(f"      {w}")


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--zestaw", help="nazwa zestawu z zestawy_nlu.json (domyślnie wszystkie)")
    p.add_argument("--powtorzenia", type=int, default=1,
                   help="ile razy przepuścić każdy zestaw (model nie zawsze odpowiada tak samo; ER 6.2)")
    p.add_argument("--przerwa", type=float, default=PRZERWA_S, help="sekundy przerwy między zapytaniami")
    p.add_argument("--bez-zapisu", action="store_true", help="nie zapisuj wyniku (np. próba na fałszywym serwerze)")
    p.add_argument("--podsumuj", action="store_true", help="bez klucza: podsumuj wszystkie zapisane uruchomienia i zakończ")
    a = p.parse_args()
    dane = json.loads((KATALOG / "zestawy_nlu.json").read_text(encoding="utf-8"))["zestawy"]
    nazwy = [a.zestaw] if a.zestaw else list(dane)
    plik = KATALOG / "wyniki_nlu_zestawy.json"
    wyniki = json.loads(plik.read_text(encoding="utf-8")) if plik.exists() else {"uruchomienia": []}
    if a.podsumuj:
        podsumuj(wyniki, nazwy)
        return
    klucz = os.environ.get("DORADCA_KLUCZ", "").strip()
    if not klucz:
        sys.exit("Brak klucza. Wpisz: read -rs DORADCA_KLUCZ && export DORADCA_KLUCZ")
    konf = json.loads((KATALOG.parent / "konfiguracja.json").read_text(encoding="utf-8"))["dostawcy"]["groq"]
    ust = {"url": os.environ.get("DORADCA_API_URL") or konf["url"], "klucz": klucz, "model": konf["model"], "model_nlu": konf["model_nlu"]}
    wersja = wersja_kodu()
    print(f"Wersja kodu: {wersja or '(nieznana)'}", flush=True)

    pierwsze = True
    for nazwa in nazwy:
        z = dane[nazwa]
        for k in range(1, a.powtorzenia + 1):
            print(f"\n== {nazwa}: {z['wymaganie']}" + (f" (powtórzenie {k}/{a.powtorzenia})" if a.powtorzenia > 1 else ""), flush=True)
            wiersze, trafione = [], 0
            for i, w in enumerate(z["wiadomosci"], 1):
                if not pierwsze:
                    time.sleep(a.przerwa)
                pierwsze = False
                try:
                    nlu = rozpoznaj(w, ust)
                except DziennyLimit as e:
                    print(f"\nDzienny limit zapytań Groq dla modelu {konf['model_nlu']} się wyczerpał (spróbuj za {e}). "
                          f"Ten przebieg ({i - 1} z {len(z['wiadomosci'])} wiadomości) nie jest zapisany; "
                          "wcześniejsze pełne przebiegi są w testy/wyniki_nlu_zestawy.json.")
                    sys.exit(1)
                intencja = nlu["intencja"] if nlu else None
                ok = intencja in z["akceptowane"]
                trafione += ok
                print(f"{i:2}. {'OK ' if ok else 'ŹLE'} {intencja or '(niezrozumiane)':20} {w}", flush=True)
                wiersze.append({"wiadomosc": w, "intencja": intencja, "pewnosc": (nlu or {}).get("pewnosc"), "ok": ok})
            zaliczone = trafione >= z["prog"]
            print(f"Wynik: {trafione}/{len(z['wiadomosci'])} (próg {z['prog']}): {'ZALICZONE' if zaliczone else 'NIEZALICZONE'}")
            wyniki["uruchomienia"].append({"data": time.strftime("%Y-%m-%d %H:%M"), "zestaw": nazwa, "model": konf["model_nlu"],
                                           "wersja_kodu": wersja,
                                           **({"powtorzenie": f"{k}/{a.powtorzenia}"} if a.powtorzenia > 1 else {}),
                                           "wynik": f"{trafione}/{len(z['wiadomosci'])}", "prog": z["prog"],
                                           "zaliczone": zaliczone, "wiadomosci": wiersze})
            if not a.bez_zapisu:  # zapis po każdym przebiegu: przerwanie (np. dzienny limit) nie kasuje wcześniejszych
                plik.write_text(json.dumps(wyniki, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\nBez zapisu." if a.bez_zapisu else f"\nZapisano: {plik}")
    if not a.bez_zapisu:
        podsumuj(wyniki, nazwy)


if __name__ == "__main__":
    main()
