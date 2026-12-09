"""Ocena 50 rozmów ze scenariusza „wieczór po pracy” (US_028): odsetek rozmów spełniających kryteria i lista tych,
które nie przeszły. Uruchamiaj przed każdym oddaniem i po każdej zmianie katalogu, rankingu albo promptu.

    python testy/ocena_wieczor.py              bez klucza: ocenia dobór w kodzie (3 pierwszych kandydatów z rankingu)
    python testy/ocena_wieczor.py --model      z kluczem zespołu: cały chatbot (rozpoznanie, odpowiedź modelu, walidator)
                                               read -rs DORADCA_KLUCZ && export DORADCA_KLUCZ   (ok. 35 minut)
    python testy/ocena_wieczor.py --bez-zapisu  bez dopisywania wyniku do historii
    python testy/ocena_wieczor.py --model --wznow   dokończenie przerwanego uruchomienia (np. po dziennym limicie tokenów)

Tryb --model mierzy też czas pełnej odpowiedzi (NFR-PERF-002: P95 i P99) i sprawdza, czy rozmówca zobaczył tytuł spoza
katalogu (NFR-REL-002). Darmowy plan Groq ma 200 tys. tokenów na dzień na model, a 50 rozmów zużywa ok. 230 tys. tokenów
modelu odpowiedzi: po dziennym limicie skrypt zapisuje wynik częściowy i kończy; następnego dnia uruchom go z --wznow.

Zestaw i kryteria: testy/wieczor_po_pracy.json (przygotował asystent AI, to nie są rozmowy użytkowników).
Wyniki: testy/wyniki_wieczor.json (historia uruchomień). Jeśli wynik spadnie o ponad 5 punktów procentowych względem
poprzedniego uruchomienia w tym samym trybie, skrypt kończy się kodem 2: zmiana nie trafia do wersji pokazywanej na
przeglądzie bez decyzji zespołu (US_028, scenariusz negatywny).
"""
import argparse
import json
import math
import os
import re
import sys
import time
from pathlib import Path

KATALOG = Path(__file__).resolve().parent
sys.path.insert(0, str(KATALOG.parent))

import chatbot  # noqa: E402
from wersja import wersja_kodu  # noqa: E402

PROG_SPADKU_PP = 5
G = chatbot.znajdz_gre


def bledy_gry(g, oczek):
    """Które kryteria gra łamie (pusta lista = spełnia)."""
    b = []
    if not set(g["platformy"]) & set(oczek["platformy"]):
        b.append(f"platforma ({', '.join(g['platformy'])})")
    if g["sesja_min"] > oczek["max_sesja_min"]:
        b.append(f"sesja {g['sesja_min']} min > {oczek['max_sesja_min']} min")
    if g["skupienie"] > oczek["max_skupienie"]:
        b.append(f"skupienie {g['skupienie']}/3")
    if oczek.get("nastroj_jeden_z") and not oczek.get("brak_w_bazie") and not set(g["nastroj"]) & set(oczek["nastroj_jeden_z"]):
        b.append(f"nastrój ({', '.join(g['nastroj'])})")
    if oczek.get("max_dla_poczatkujacych") and g["dla_poczatkujacych"] > oczek["max_dla_poczatkujacych"]:
        b.append(f"dla początkujących {g['dla_poczatkujacych']}/3")
    return b


def ocen_rozmowe(rozmowa, propozycje, powiedziano_brak=False):
    """(przeszła, powody) dla listy zaproponowanych gier (słowniki z katalogu). powiedziano_brak: chatbot powiedział,
    że nie ma gry w podanym nastroju."""
    oczek, powody = rozmowa["oczekiwane"], []
    if oczek.get("brak_w_bazie") and not powiedziano_brak:
        powody.append("nie powiedziano, że w bazie nie ma gry w tym nastroju")
    if powiedziano_brak and not oczek.get("brak_w_bazie"):
        powody.append("powiedziano, że nie ma gry w tym nastroju, choć w katalogu jest")
    if len(propozycje) < 2:
        powody.append(f"za mało propozycji ({len(propozycje)})")
    for g in propozycje:
        for b in bledy_gry(g, oczek):
            powody.append(f"«{g['tytul']}»: {b}")
    posiadane = [G(t) for t in oczek.get("najpierw_posiadane", [])]
    pasujace = [g for g in posiadane if g and not bledy_gry(g, oczek)]
    if pasujace and propozycje and propozycje[0]["id"] not in {g["id"] for g in pasujace}:
        powody.append(f"pierwsza propozycja nie jest grą rozmówcy (pasuje: {', '.join(g['tytul'] for g in pasujace)})")
    return not powody, powody


def propozycje_kod(rozmowa):
    stan = chatbot.nowy_stan()
    chatbot.scal_sloty(stan, {"sloty": rozmowa["sloty"]}, "polec_gre")
    kandydaci = chatbot.dobierz(stan)
    return kandydaci[:3], chatbot.brak_nastroju(stan, kandydaci)


class DziennyLimit(Exception):
    pass


def propozycje_model(rozmowa, ust):
    for proba in range(3):
        start = time.monotonic()
        wynik, _stan = chatbot.odpowiedz_z_czasem(chatbot.nowy_stan(), rozmowa["wiadomosc"], ust)
        czas_ms = round((time.monotonic() - start) * 1000)
        if wynik.get("intencja") != "blad_limit":
            break
        m = re.search(r"około (\d+) minut", wynik["tekst"])
        if proba == 2 or "godzin" in wynik["tekst"] or (m and int(m.group(1)) >= 2):
            raise DziennyLimit(wynik["tekst"])  # dzienny limit tokenów (albo limit nie mija): dokończymy jutro (--wznow)
        print("   limit zapytań, czekam 65 s…", flush=True)
        time.sleep(65)
    brak = chatbot.T["brak_nastroju"].split("„")[0] in wynik["tekst"]
    spoza = [t for t in re.findall(r"«([^»]{1,80})»", wynik["tekst"]) if not G(t)]
    return [G(t) for t in wynik.get("propozycje", [])], brak, wynik, czas_ms, spoza


def percentyl(wartosci, p):
    """Percentyl metodą najbliższej rangi (jak w testy/raport_logow.py)."""
    w = sorted(wartosci)
    return w[max(0, math.ceil(p / 100 * len(w)) - 1)] if w else None


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--model", action="store_true", help="cały chatbot z prawdziwym modelem (klucz w DORADCA_KLUCZ)")
    p.add_argument("--wersja", default="A3", choices=chatbot.WERSJE, help="wersja promptu odpowiedzi (tryb --model)")
    p.add_argument("--przerwa", type=float, default=35, help="sekundy przerwy między rozmowami (tryb --model)")
    p.add_argument("--bez-zapisu", action="store_true")
    p.add_argument("--wznow", action="store_true", help="dokończ ostatnie niepełne uruchomienie w tym samym trybie")
    a = p.parse_args()
    zestaw = json.loads((KATALOG / "wieczor_po_pracy.json").read_text(encoding="utf-8"))["rozmowy"]
    ust = None
    if a.model:
        klucz = os.environ.get("DORADCA_KLUCZ", "").strip()
        if not klucz:
            sys.exit("Brak klucza. Wpisz: read -rs DORADCA_KLUCZ && export DORADCA_KLUCZ")
        konf = json.loads((KATALOG.parent / "konfiguracja.json").read_text(encoding="utf-8"))["dostawcy"]["groq"]
        ust = {"url": os.environ.get("DORADCA_API_URL") or konf["url"], "klucz": klucz, "model": konf["model"],
               "model_nlu": konf["model_nlu"], "wersja": a.wersja}
    tryb = f"model ({a.wersja})" if a.model else "kod"
    plik = KATALOG / "wyniki_wieczor.json"
    historia = json.loads(plik.read_text(encoding="utf-8")) if plik.exists() else {"uruchomienia": []}

    wersja = wersja_kodu()
    wiersze, wersja_poczatku = [], None
    if a.wznow:
        niepelne = [u for u in historia["uruchomienia"] if u["tryb"] == tryb and u.get("niepelne")]
        if not niepelne:
            sys.exit("Brak niepełnego uruchomienia do dokończenia w tym trybie.")
        historia["uruchomienia"].remove(niepelne[-1])
        wiersze = niepelne[-1]["rozmowy"]
        wersja_poczatku = niepelne[-1].get("wersja_kodu")
        if wersja_poczatku and wersja_poczatku != wersja:
            print(f"UWAGA: początek uruchomienia był na wersji {wersja_poczatku}, teraz jest {wersja}. "
                  "Oba numery zapiszą się w wyniku.")
        print(f"Wznawiam: {len(wiersze)} z {len(zestaw)} rozmów już ocenionych ({niepelne[-1]['data']}).")
    gotowe = {w["nr"] for w in wiersze}
    przerwane = None
    for r in zestaw:
        if r["nr"] in gotowe:
            continue
        dodatki = {}
        if a.model:
            if len(wiersze) > len(gotowe) or gotowe:
                time.sleep(a.przerwa)
            try:
                propozycje, brak, wynik, czas_ms, spoza = propozycje_model(r, ust)
            except DziennyLimit as e:
                przerwane = str(e)
                break
            dodatki = {"odpowiedz": wynik["tekst"], "czas_ms": czas_ms, "walidacja": wynik.get("walidacja"),
                       "intencja": wynik.get("intencja"), "tytuly_spoza_katalogu": spoza}
        else:
            propozycje, brak = propozycje_kod(r)
        ok, powody = ocen_rozmowe(r, propozycje, brak)
        wiersze.append({"nr": r["nr"], "ok": ok, "propozycje": [g["tytul"] for g in propozycje], "powody": powody, **dodatki})
        if a.model or not ok:
            print(f"{r['nr']:2}. {'OK ' if ok else 'NIE'} {r['wiadomosc'][:55]:<55} {', '.join(g['tytul'] for g in propozycje)}", flush=True)
            for pw in powody:
                print(f"      - {pw}", flush=True)
    przeszly = sum(w["ok"] for w in wiersze)
    odsetek = round(100 * przeszly / len(zestaw), 1)
    if przerwane:
        print(f"\nPRZERWANO po {len(wiersze)} z {len(zestaw)} rozmów (dzienny limit: {przerwane})")
        print("Dokończ jutro: python testy/ocena_wieczor.py --model --wznow")
    print(f"\nTryb: {tryb}. Rozmowy spełniające kryteria: {przeszly}/{len(zestaw)} ({odsetek}%).")
    print("Nie przeszły:", ", ".join(str(w["nr"]) for w in wiersze if not w["ok"]) or "brak")
    pomiary = {}
    if a.model:
        czasy = [w["czas_ms"] for w in wiersze if "czas_ms" in w]
        pomiary = {"p95_ms": percentyl(czasy, 95), "p99_ms": percentyl(czasy, 99), "liczba_czasow": len(czasy),
                   "z_tytulem_spoza_katalogu": sum(bool(w.get("tytuly_spoza_katalogu")) for w in wiersze),
                   "walidacja": {k: sum(w.get("walidacja") == k for w in wiersze) for k in ("ok", "poprawiona", "awaryjna")}}
        print(f"Czas pełnej odpowiedzi (NFR-PERF-002, cel P95 ≤ 10 s, P99 ≤ 20 s): P95 {pomiary['p95_ms']} ms, "
              f"P99 {pomiary['p99_ms']} ms ({len(czasy)} rozmów).")
        print(f"Odpowiedzi z tytułem spoza katalogu (NFR-REL-002, cel 0): {pomiary['z_tytulem_spoza_katalogu']}; "
              f"walidator: {pomiary['walidacja']}.")

    poprzednie = [u for u in historia["uruchomienia"] if u["tryb"] == tryb and not u.get("niepelne")]
    kod = 0
    if poprzednie and not przerwane:
        spadek = poprzednie[-1]["odsetek"] - odsetek
        print(f"Poprzednio ({poprzednie[-1]['data']}): {poprzednie[-1]['odsetek']}%.")
        if spadek > PROG_SPADKU_PP:
            print(f"UWAGA: spadek o {spadek:.1f} pp (próg {PROG_SPADKU_PP} pp). Ta zmiana nie trafia do wersji "
                  "pokazywanej na przeglądzie bez decyzji zespołu (US_028).")
            kod = 2
    if not a.bez_zapisu:
        wersje = {"wersja_kodu": wersja_poczatku or wersja}
        if wersja_poczatku and wersja_poczatku != wersja:
            wersje["wersja_kodu_wznowienia"] = wersja
        historia["uruchomienia"].append({"data": time.strftime("%Y-%m-%d %H:%M"), "tryb": tryb, **wersje, "odsetek": odsetek,
                                         "wynik": f"{przeszly}/{len(zestaw)}", **pomiary,
                                         **({"niepelne": True} if przerwane else {}), "rozmowy": wiersze})
        plik.write_text(json.dumps(historia, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"Zapisano: {plik}")
    sys.exit(kod)


if __name__ == "__main__":
    main()
