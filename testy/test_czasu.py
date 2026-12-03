"""Test czasów oczekiwania (US_020) na fałszywym serwerze modelu, bez prawdziwego klucza.

    python testy/test_czasu.py

Dla każdego trybu robi 10 prób naraz (żeby test trwał ok. 1,5 minuty, a nie kilkanaście):
- wolno      (odpowiedź po ok. 15 s): po 10 s „Jeszcze chwilę…”, potem zwykła odpowiedź, nie awaria,
- zawieszony (odpowiedź po 60 s):     po 10 s „Jeszcze chwilę…”, najpóźniej po 45 s komunikat o awarii z przyciskiem,
- limit_dlugi (429, czekanie 5 min):  od razu komunikat z czasem oczekiwania, bez czekania,
- ok:                                 zwykła odpowiedź bez „Jeszcze chwilę…”.
Sprawdzana jest funkcja chatbot.odpowiedz_z_czasem, której używa okno czatu (app.py).
"""
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from http.server import ThreadingHTTPServer
from pathlib import Path

KATALOG = Path(__file__).resolve().parent
sys.path.insert(0, str(KATALOG.parent))
sys.path.insert(0, str(KATALOG))

import chatbot  # noqa: E402
import falszywy_serwer  # noqa: E402

PROB = 10
WIADOMOSC = "mam godzinę, gram na PC"


def jedna_proba(url):
    stan = chatbot.nowy_stan()
    stan["sloty"].update(czas_min=60, platformy=["PC"])  # od razu dobór gier (pełna droga: NLU i odpowiedź modelu)
    ust = {"url": url, "klucz": "test", "model": "openai/gpt-oss-120b", "model_nlu": "openai/gpt-oss-20b",
           "wersja": "A2"}
    zdarzenia = []
    start = time.monotonic()
    wynik, _ = chatbot.odpowiedz_z_czasem(stan, WIADOMOSC, ust,
                                          pokaz=lambda co: zdarzenia.append((co, time.monotonic() - start)))
    return wynik, zdarzenia, time.monotonic() - start


def seria(url, tryb, warunek):
    falszywy_serwer.TRYB.update(tryb=tryb, zapytania=0)
    with ThreadPoolExecutor(PROB) as pula:
        wyniki = list(pula.map(lambda _: jedna_proba(url), range(PROB)))
    udane = 0
    for nr, (wynik, zdarzenia, czas) in enumerate(wyniki, 1):
        ok, opis = warunek(wynik, zdarzenia, czas)
        udane += ok
        if not ok:
            print(f"  próba {nr}: BŁĄD {opis}")
    czasy = sorted(round(w[2], 1) for w in wyniki)
    print(f"{tryb:12} {udane}/{PROB}  czasy: {czasy[0]}–{czasy[-1]} s  przykład: {wyniki[0][0]['tekst'][:70]!r}")
    return udane == PROB


def dluzej_po_10(zdarzenia):
    return any(co == "dluzej" and 9.9 <= t <= 11 for co, t in zdarzenia)


def warunek_wolno(w, z, czas):
    ok = dluzej_po_10(z) and not w["intencja"].startswith("blad_") and w["propozycje"] and czas < 45
    return ok, f"zdarzenia={z} intencja={w['intencja']} czas={czas:.1f}"


def warunek_zawieszony(w, z, czas):
    ok = dluzej_po_10(z) and w["tekst"] == chatbot.T["awaria"] and w["czlowiek"] and czas <= 46
    return ok, f"zdarzenia={z} tekst={w['tekst'][:40]!r} czas={czas:.1f}"


def warunek_limit(w, z, czas):
    ok = w["tekst"] == chatbot.T["limit"].format(czas="około 5 minut") and czas < 3 and not z
    return ok, f"tekst={w['tekst']!r} czas={czas:.1f}"


def warunek_ok(w, z, czas):
    ok = not z and w["propozycje"] and czas < 5
    return ok, f"zdarzenia={z} intencja={w['intencja']} czas={czas:.1f}"


def main():
    serwer = ThreadingHTTPServer(("127.0.0.1", 0), falszywy_serwer.Obsluga)
    serwer.daemon_threads = True
    threading.Thread(target=serwer.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{serwer.server_address[1]}"
    print(f"Fałszywy serwer: {url}, {PROB} prób na tryb. Budżet {chatbot.BUDZET_S} s, „Jeszcze chwilę…” po "
          f"{chatbot.PROG_DLUZEJ_S} s.")
    wszystko = all([seria(url, "ok", warunek_ok), seria(url, "limit_dlugi", warunek_limit),
                    seria(url, "wolno", warunek_wolno), seria(url, "zawieszony", warunek_zawieszony)])
    serwer.shutdown()
    print("WYNIK:", "wszystko zaliczone" if wszystko else "są błędy")
    sys.exit(0 if wszystko else 1)


if __name__ == "__main__":
    main()
