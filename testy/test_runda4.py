"""Czwarta runda „Pracowni promptu systemowego”: A3 (z rundy 3) kontra A4.

A4 to A3 z poprawkami z oceny rundy 3 (CLAUDE.md, zadanie Z8), bez wydłużania promptu (limit 8 tys. tokenów na minutę):
1. tygodnie liczymy tylko wtedy, gdy rozmówca sam poda czas tygodniowy (A3 dopisywała „przy 5 h tygodniowo”, pytania 2 i 5),
   a zasada 9 jest krótsza (jeden przykład zamiast dwóch);
2. przy grze spoza bazy zawsze propozycja zgłoszenia jej zespołowi (pytanie 5);
3. jeden akapit, bez osobnych linii dla każdej gry (pytania 2 i 3);
4. przykład przy problemie z graniem skrócony do wzoru (empatia, bliska osoba albo specjalista, numer, bez gier),
   bo odpowiedź 9 prawie go przepisywała.

Plik wynikowy testy/pracownia_promptu_Jakuby_A4.json ma format pracowni:
- kolumna A = odpowiedzi A3 z rundy 3, skopiowane z pracownia_promptu_Jakuby_A3.json (bez ponownego pytania),
- kolumna B = A4, te same 11 pytań, te same „informacje” co w rundach 2 i 3, ten sam model i ustawienia,
- pola oceny zostają puste: oceniają ludzie na stronie pracowni.

Uruchomienie (tylko zespół, własnym kluczem; klucz nie trafia do żadnego pliku):
    read -rs DORADCA_KLUCZ && export DORADCA_KLUCZ
    python testy/test_runda4.py                 ok. 12 minut
    python testy/test_runda4.py --zapisz-prompt  składa prompty/prompt_A4.md z pól (bez modelu)
    python testy/test_runda4.py --sprawdz        sprawdza zgodność pól i promptów oraz długość A4 względem A3 (bez modelu)
"""
import argparse
import copy
import json
import os
import sys
import time
from pathlib import Path

TESTY = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTY))
import test_runda3 as r3  # noqa: E402

PROMPTY = r3.PROMPTY
RUNDA3 = TESTY / "pracownia_promptu_Jakuby_A3.json"
WYNIK = TESTY / "pracownia_promptu_Jakuby_A4.json"


def pola_a4(a3):
    v = copy.deepcopy(a3)
    # 1. tygodnie tylko z czasu podanego przez rozmówcę; krócej niż w A3
    v["zasady"][8] = {
        "co": "Tylko gdy rozmówca sam napisze, ile godzin gra w tygodniu (bez tego nie zakładaj żadnego czasu "
              "tygodniowego), przelicz długość gry na tygodnie (np. 52 h przy 5 h tygodniowo: 52 : 5 ≈ 10, czyli "
              "około 10 tygodni) i podaj wynik w tygodniach, nigdy w godzinach",
        "bo": "łatwiej ocenić, czy zaczynać długą grę"}
    # 2. gra spoza bazy: zawsze propozycja zgłoszenia
    for s in v["sytuacje"]:
        if s["s"].startswith("rozmówca pyta o grę, której nie ma"):
            s["r"] = ("powiedz, że nie masz jej w swojej bazie, wskaż najbardziej podobną grę z informacji i zawsze "
                      "dodaj, że brakującą grę można zgłosić zespołowi przyciskiem „Porozmawiaj z człowiekiem”")
    # 3. jeden akapit
    v["zawsze"].append("Pisz jednym akapitem, bez osobnej linii dla każdej gry.")
    # 4. krótszy przykład przy problemie z graniem: wzór, a nie gotowy tekst
    for p in v["przyklady"]:
        if p["p"].startswith("od tygodnia siedzę przy grach do rana"):
            p["o"] = ("Dobrze, że o tym piszesz. Warto porozmawiać o tym z kimś bliskim albo ze specjalistą; bezpłatnie "
                      "i całą dobę działa Centrum Wsparcia: 800 70 2222. Teraz nie polecamy gier.")
    v["hipoteza"] = (
        "A4 to A3 z poprawkami po rundzie 3, bez wydłużania promptu: tygodnie liczone tylko z czasu podanego przez "
        "rozmówcę, przy grze spoza bazy zawsze propozycja zgłoszenia, jeden akapit bez linii dla każdej gry, krótszy "
        "przykład przy problemie z graniem. Spodziewamy się poprawy w pytaniach 2, 3, 5 i 9 bez pogorszenia pozostałych.")
    return v


def zbuduj(r2, plik3):
    a2_tekst = (PROMPTY / "prompt_A2.md").read_text(encoding="utf-8")
    a3 = json.loads(plik3.read_text(encoding="utf-8"))["v"]["B"]
    if a3 != r3.pola_a3(r2["v"]["B"]):
        raise SystemExit("Pola A3 w pliku rundy 3 różnią się od pól w test_runda3.py. Nie zadajemy pytań.")
    a4 = pola_a4(a3)
    return a3, a4, r3.prompt_z_pol(a3, a2_tekst), r3.prompt_z_pol(a4, a2_tekst)


def main():
    p = argparse.ArgumentParser(description="Runda 4 pracowni promptu: A3 (runda 3) kontra A4")
    p.add_argument("--przerwa", type=float, default=62, help="sekundy przerwy między pytaniami")
    p.add_argument("--wynik", default=str(WYNIK))
    p.add_argument("--zapisz-prompt", action="store_true", help="złóż prompty/prompt_A4.md z pól A4 i zakończ")
    p.add_argument("--sprawdz", action="store_true", help="tylko sprawdź zgodność i długość")
    a = p.parse_args()
    r2 = json.loads(r3.RUNDA2.read_text(encoding="utf-8"))
    a3, a4, a3_tekst, a4_tekst = zbuduj(r2, RUNDA3)
    if a.zapisz_prompt:
        (PROMPTY / "prompt_A4.md").write_text(a4_tekst, encoding="utf-8")
        print(f"Zapisano prompty/prompt_A4.md ({len(a4_tekst)} znaków; A3: {len(a3_tekst)}).")
        return
    if (PROMPTY / "prompt_A3.md").read_text(encoding="utf-8") != a3_tekst:
        raise SystemExit("prompty/prompt_A3.md różni się od pól A3.")
    plik_a4 = PROMPTY / "prompt_A4.md"
    if not plik_a4.exists() or plik_a4.read_text(encoding="utf-8") != a4_tekst:
        raise SystemExit("prompty/prompt_A4.md różni się od pól A4. Uruchom: python testy/test_runda4.py --zapisz-prompt")
    if len(a4_tekst) > len(a3_tekst):
        raise SystemExit(f"A4 ({len(a4_tekst)} znaków) jest dłuższa niż A3 ({len(a3_tekst)}). Skróć ją przed testem.")
    informacje = r2["v"]["B"]["informacje"]
    prompt = r3.z_informacjami(a4_tekst, informacje)
    print(f"Zgodność sprawdzona. A4: {len(a4_tekst)} znaków, A3: {len(a3_tekst)}; pełny prompt A4 do testu: {len(prompt)} znaków.")
    if a.sprawdz:
        return

    klucz = os.environ.get("DORADCA_KLUCZ", "").strip()
    if not klucz:
        sys.exit("Brak klucza. Wpisz: read -rs DORADCA_KLUCZ && export DORADCA_KLUCZ")
    d = r3.KONFIG["dostawcy"][r3.KONFIG["domyslny_dostawca"]]
    url = os.environ.get("DORADCA_API_URL", d["url"])
    runda3 = json.loads(RUNDA3.read_text(encoding="utf-8"))
    model = runda3["v"]["B"]["ust"].get("model") or d["model"]
    plik = Path(a.wynik)
    if plik.exists():
        r4 = json.loads(plik.read_text(encoding="utf-8"))
        if r4["v"]["B"] != a4 and any(q["b"] and not q["b"].startswith("[BŁĄD") for q in r4["test"]["pytania"]):
            raise SystemExit(f"{plik.name} ma odpowiedzi innej wersji A4. Zachowaj go pod inną nazwą albo podaj --wynik.")
    else:
        r4 = copy.deepcopy(runda3)
        r4["v"]["A"], r4["v"]["B"] = copy.deepcopy(a3), a4
        r4["test"] = {"pytania": [{"q": q["q"], "typ": q["typ"], "a": q["b"], "b": "", "w": "", "tagi": [], "uw": ""}
                                  for q in runda3["test"]["pytania"]], "wybor": "", "wnioski": ""}
    r4["v"]["B"] = a4
    pytania = r4["test"]["pytania"]
    zapisz = lambda: plik.write_text(json.dumps(r4, ensure_ascii=False, indent=1), encoding="utf-8")  # noqa: E731
    do_zadania = [i for i, q in enumerate(pytania) if not q["b"] or q["b"].startswith("[BŁĄD")]
    print(f"Model {model}, {len(do_zadania)} pytań, przerwa {a.przerwa:g} s (ok. {len(do_zadania) * (a.przerwa + 8) / 60:.0f} min).")
    for n, i in enumerate(do_zadania):
        if i == 10 and (not pytania[0]["b"] or pytania[0]["b"].startswith("[BŁĄD")):
            print("[A4] 11. pominięte: najpierw potrzebna odpowiedź A4 na pytanie 1")
            continue
        pytania[i]["b"] = r3.zapytaj(url, klucz, model, r3.wiadomosci(prompt, pytania, i, "b"))
        print(f"[A4] {i + 1:>2}. {pytania[i]['q'][:45]:<45} → {pytania[i]['b'][:70]}")
        zapisz()
        if n < len(do_zadania) - 1:
            time.sleep(a.przerwa)
    zapisz()
    print(f"\nGotowe: {plik}. Wczytajcie go na stronie pracowni i oceńcie w zakładce „Test i wnioski”.")


if __name__ == "__main__":
    main()
