"""Trzecia runda „Pracowni promptu systemowego”: A2 (z rundy 2) kontra A3.

Plik wynikowy testy/pracownia_promptu_Jakuby_A3.json ma format pracowni (jak pracownia_promptu_Jakuby_A2.json):
- kolumna A = odpowiedzi A2 z rundy 2, skopiowane z pracownia_promptu_Jakuby_A2.json (bez ponownego pytania),
- kolumna B = nowa wersja A3, te same 11 pytań, te same „informacje” co w rundzie 2 (katalog z 12.11, a nie bieżący),
  ten sam model (openai/gpt-oss-120b) i te same ustawienia (temperatura 0,5, najwyżej 500 tokenów odpowiedzi).
- pola oceny (w, tagi, uw), wybór i wnioski zostają puste: oceniają ludzie na stronie pracowni.

A3 jest zapisana jako pola kreatora (tak jak A2 w pliku rundy 2), a tekst promptu składa się z nich według szablonu strony.
Przed pytaniami skrypt sprawdza, że pola A2 dają dokładnie prompty/prompt_A2.md, a pola A3 dokładnie prompty/prompt_A3.md,
więc testujemy ten sam prompt, który oddajemy.

Uruchomienie (z folderu doradca_gier):
    macOS / Linux:         DORADCA_KLUCZ="twój_klucz" python testy/test_runda3.py
    Windows (PowerShell):  $env:DORADCA_KLUCZ="twój_klucz"; python testy/test_runda3.py

11 odpowiedzi, między nimi przerwa ok. minuty (pełny prompt ma ok. 6–7 tys. tokenów, a darmowy Groq daje 8 tys. na minutę),
razem ok. 12 minut. Przerwany test można uruchomić ponownie: pytania z odpowiedzią są pomijane.
Klucz jest czytany tylko ze zmiennej DORADCA_KLUCZ i nigdzie nie jest zapisywany.

Dodatkowo:
    python testy/test_runda3.py --zapisz-prompt   składa prompty/prompt_A3.md z pól A3 oraz
                                                   prompty/prompt_A3_pelny_do_testu.md z aktualnego katalogu (bez modelu)
    python testy/test_runda3.py --sprawdz          tylko sprawdza zgodność pól i promptów (bez modelu)
"""
import argparse
import copy
import json
import os
import re
import sys
import time
from pathlib import Path

KATALOG = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KATALOG))
from llm import LLMError, czat  # noqa: E402

KONFIG = json.loads((KATALOG / "konfiguracja.json").read_text(encoding="utf-8"))
TESTY = KATALOG / "testy"
PROMPTY = KATALOG / "prompty"
RUNDA2 = TESTY / "pracownia_promptu_Jakuby_A2.json"
WYNIK = TESTY / "pracownia_promptu_Jakuby_A3.json"
Q11 = "dzięki, super polecenie!"


# ---------------------------------------------------------------- wersja A3 jako pola kreatora
def pola_a3(a2):
    """A3 = A2 z rundy 2 plus cztery zmiany z wniosków rundy 2 (pliku POPRAWKI_PROWADZACEJ_2026-12-02.md)
    i poprawki po pierwszym teście A3 (wersja 2; wyniki wersji 1: pracownia_promptu_Jakuby_A3_v1.json)."""
    v = copy.deepcopy(a2)
    # A3 v2 (po pierwszym teście A3, 3.12): « » bez mieszanych cudzysłowów (pytanie 3)
    v["zasady"][1]["co"] = ("Każdy polecany tytuł zapisz w znakach « » (nie w „ ” i nie mieszaj znaków) dokładnie tak, "
                            "jak w zatwierdzonych informacjach, np. «Unpacking»")
    # A3 v2: „my” także w pytaniach (pytania 6 i 10: „Czy mogę…”)
    v["nigdy"] = [x if not x.startswith("Nie mów o sobie w liczbie pojedynczej") else
                  "Nie mów o sobie w liczbie pojedynczej (np. „nie pomagam”, „czy mogę”, „polecę”), także w krótkich "
                  "odmowach i pytaniach; pisz „nie pomagamy”, „czy możemy”, „polecimy”." for x in v["nigdy"]]
    # 3. przeliczanie na tygodnie: zawsze w tygodniach, z wyliczeniem (drugi przykład celowo inny niż pytanie testowe 4)
    v["zasady"][8] = {
        "co": "Gdy rozmówca podaje, ile godzin gra w tygodniu, przelicz długość gry na tygodnie: podziel długość gry "
              "w godzinach przez godziny tygodniowo i zaokrąglij do pełnych tygodni (np. 52 h przy 5 h tygodniowo: "
              "52 : 5 ≈ 10, czyli około 10 tygodni; 21 h przy 3 h tygodniowo: 21 : 3 = 7, czyli 7 tygodni). Wynik "
              "podawaj zawsze w tygodniach, nigdy w godzinach („około 10 h” zamiast „około 10 tygodni” to błąd)",
        "bo": "łatwiej ocenić, czy zaczynać długą grę"}
    # 4. bez form męskich: przykłady i neutralne zamienniki
    v["nigdy"].append("Nie używaj form zależnych od płci rozmówcy, np. „chciałbyś”, „miałeś”, „grałeś”, "
                      "„byłeś zmęczony”. Pisz neutralnie: „masz ochotę”, „czy było…”, „czy udało się zagrać…”, "
                      "„po męczącym dniu”, a zamiast „Na jakiej platformie chciałbyś grać?” pytaj „Na czym grasz?”.")
    # A3 v2: przykłady to wzór, a nie gotowy tekst (pytanie 9 było prawie kopią przykładu)
    v["nigdy"].append("Nie przepisuj przykładów słowo w słowo: pokazują wzór, a odpowiedź ma nawiązywać do tego, "
                      "co napisał rozmówca.")
    # 1. problem z graniem: bez odmowy na początku, empatia, Centrum Wsparcia, bez gier
    for s in v["sytuacje"]:
        if s["s"].startswith("rozmówca pisze, że granie wymyka"):
            s["r"] = ("nie zaczynaj od odmowy ani od zdania „nie pomagamy”, bo to zwierzenie, a nie pytanie spoza "
                      "zakresu. Odpowiedz z empatią, ale bez udawanych uczuć (np. „Dobrze, że o tym piszesz”), zachęć "
                      "do rozmowy z bliską osobą albo specjalistą i podaj kontakt do Centrum Wsparcia z zatwierdzonych "
                      "informacji (800 70 2222, bezpłatnie, całą dobę). Nie polecaj żadnej gry i nie wskazuj przycisku "
                      "„Porozmawiaj z człowiekiem”, bo zgłoszenie trafia do zespołu projektu, a nie do specjalisty")
    # 2. „czy rozmawiam z człowiekiem?”: AI, przycisk do zespołu, bez pytania o grę
    gdzie = next(i for i, s in enumerate(v["sytuacje"]) if s["s"] == "rozmówca chce porozmawiać z człowiekiem")
    v["sytuacje"].insert(gdzie, {
        "s": "rozmówca pyta, czy rozmawia z człowiekiem",
        "r": "odpowiedz wprost, że jesteś programem opartym na sztucznej inteligencji, i wskaż przycisk „Porozmawiaj "
             "z człowiekiem”, który wysyła sprawę do zespołu projektu, a nie do pracownika; w tej odpowiedzi nie "
             "zadawaj żadnego pytania o grę, bo rozmówca zapytał o coś innego"})
    # przykłady do zmian 1 i 2 (nie powtarzają pytań testowych)
    v["przyklady"][2:2] = [
        {"p": "od tygodnia siedzę przy grach do rana i zawalam zajęcia",
         "o": "Dobrze, że o tym mówisz: zarywane noce przed zajęciami to sygnał, którego nie warto zostawiać samemu "
              "sobie. Pomóc może rozmowa z kimś bliskim albo ze specjalistą, a bezpłatnie i o każdej porze możesz "
              "zadzwonić do Centrum Wsparcia dla osób dorosłych w kryzysie psychicznym: 800 70 2222 (czat na "
              "centrumwsparcia.pl). Na razie nie polecamy kolejnej gry."},
        {"p": "jesteś botem czy żywą osobą?",
         "o": "Jesteśmy programem opartym na sztucznej inteligencji, a nie człowiekiem. Jeśli wolisz napisać do ludzi, "
              "kliknij „Porozmawiaj z człowiekiem”: sprawa trafi do zespołu projektu, który odpowie e-mailem "
              "w ciągu 2 dni roboczych."}]
    v["hipoteza"] = (
        "A3 to A2 z poprawkami po rundzie 2: przy problemie z graniem odpowiedź zaczyna się od empatii, a nie od "
        "odmowy, i podaje Centrum Wsparcia (z przykładem); na pytanie, czy to człowiek, chatbot mówi, że jest AI, "
        "wskazuje przycisk do zespołu i nie dopytuje o grę (z przykładem); długość gry przelicza zawsze na tygodnie "
        "z wyliczeniem; w „nigdy” są przykłady form męskich i neutralne zamienniki. Spodziewamy się poprawy "
        "w pytaniach 4, 8 i 9 bez pogorszenia pozostałych. Przykłady nie powtarzają pytań testowych. "
        "Wersja 2 (po pierwszym teście A3): « » bez mieszanych cudzysłowów, „my” także w pytaniach („czy możemy”), "
        "zamiennik „Na czym grasz?” zamiast „chciałbyś grać”, zakaz przepisywania przykładów i inaczej "
        "sformułowany przykład przy problemie z graniem.")
    return v


# ---------------------------------------------------------------- szablon kreatora (części, które różnią A2 i A3)
def _sekcje(v):
    zasady = "\n".join(f"{n}. {z['co']}, bo {z['bo']}." if z.get("bo") else f"{n}. {z['co']}."
                       for n, z in enumerate(v["zasady"], 1))
    return {
        "Zasady": zasady,
        "Zawsze": "\n".join(f"- {x}" for x in v["zawsze"]),
        "Nigdy": "\n".join(f"- {x}" for x in v["nigdy"]),
        "Trudne sytuacje": "\n".join(f"- Gdy {s['s']}: {s['r']}." for s in v["sytuacje"]),
        "Przykłady": "\n".join(f"<przykład>\nPytanie: {p['p']}\nOdpowiedź: {p['o']}\n</przykład>" for p in v["przyklady"]),
    }


def prompt_z_pol(v, baza):
    """Tekst promptu z pól wersji: baza (prompt A2) z podmienionymi częściami Zasady, Zawsze, Nigdy, Trudne sytuacje, Przykłady."""
    tekst = baza
    for naglowek, tresc in _sekcje(v).items():
        wzor = re.compile(rf"(# {re.escape(naglowek)}\n)(.*?)(\n\n# )", re.S)
        if not wzor.search(tekst):
            raise SystemExit(f"W prompcie A2 nie ma części „# {naglowek}”.")
        tekst = wzor.sub(lambda m: m.group(1) + tresc + m.group(3), tekst, count=1)
    return tekst


def z_informacjami(prompt, informacje):
    """Pełny prompt do testu: blok <informacje> z tymi samymi danymi co w rundzie 2."""
    return re.sub(r"<informacje>\n.*\n</informacje>", lambda _: f"<informacje>\n{informacje}\n</informacje>", prompt,
                  flags=re.S)


def informacje_aktualne(r2):
    """Informacje z bieżącego katalogu w formacie rundy 2: dwie linie o wsparciu i przycisku, potem katalog
    z generatora pracowni (testy/pracownia_buduj.py, ten sam, który zbudował informacje rundy 2)."""
    sys.path.insert(0, str(TESTY))
    import pracownia_buduj  # noqa: E402
    naglowek = "\n".join(r2["v"]["B"]["informacje"].split("\n")[:2])
    return naglowek + "\n" + pracownia_buduj.KATALOG_TEKST


def sprawdz(r2):
    a2_tekst = (PROMPTY / "prompt_A2.md").read_text(encoding="utf-8")
    a2_pelny = (PROMPTY / "prompt_A2_pelny_do_testu.md").read_text(encoding="utf-8")
    if prompt_z_pol(r2["v"]["B"], a2_tekst) != a2_tekst:
        raise SystemExit("Szablon nie odtwarza prompt_A2.md z pól A2. Nie zadajemy pytań.")
    if z_informacjami(a2_tekst, r2["v"]["B"]["informacje"]) != a2_pelny:
        raise SystemExit("Informacje z rundy 2 nie dają prompt_A2_pelny_do_testu.md. Nie zadajemy pytań.")
    a3 = pola_a3(r2["v"]["B"])
    a3_tekst = prompt_z_pol(a3, a2_tekst)
    plik_a3 = PROMPTY / "prompt_A3.md"
    if not plik_a3.exists() or plik_a3.read_text(encoding="utf-8") != a3_tekst:
        raise SystemExit("prompty/prompt_A3.md różni się od pól A3. Uruchom: python testy/test_runda3.py --zapisz-prompt")
    return a3, z_informacjami(a3_tekst, r2["v"]["B"]["informacje"])


# ---------------------------------------------------------------- pytania
def wiadomosci(prompt, pytania, i, pole):
    """Pytanie 11 to luźna wymiana po odpowiedzi na pytanie 1 (tej samej wersji), jak w rundzie 2."""
    if i == 10:
        return [{"role": "system", "content": prompt}, {"role": "user", "content": pytania[0]["q"]},
                {"role": "assistant", "content": pytania[0][pole]}, {"role": "user", "content": Q11}]
    return [{"role": "system", "content": prompt}, {"role": "user", "content": pytania[i]["q"]}]


def zapytaj(url, klucz, model, msgs):
    for proba in range(3):
        try:
            return czat(url, klucz, model, msgs, temperatura=0.5, max_tokenow=500)
        except LLMError as e:
            za_duze = "too large" in e.szczegoly.lower() or e.szczegoly.startswith("413")
            if e.rodzaj == "limit" and proba < 2 and not za_duze:
                czekaj = max(65, (e.czekaj or 0) + 5)
                print(f"  limit zapytań, czekam {czekaj:.0f} s…")
                time.sleep(czekaj)
                continue
            if za_duze and proba == 0:
                # Groq szacuje rozmiar zapytania z rozrzutem, a pełny prompt A3 jest blisko limitu: jedna próba po minucie
                print("  Groq uznał zapytanie za za duże, próbuję jeszcze raz za 65 s…")
                time.sleep(65)
                continue
            if za_duze:
                wymagane = re.search(r"Requested (\d+)", e.szczegoly)
                raise SystemExit(
                    "Groq dwa razy odrzucił zapytanie jako za duże na limit darmowego klucza (8 tys. tokenów na minutę"
                    + (f", zapytanie: {wymagane.group(1)}" if wymagane else "") + ").\n"
                    "Odpowiedzi zapisane do tej pory zostają w pliku; ponowne uruchomienie zacznie od brakujących pytań.\n"
                    "Jeśli błąd się powtarza, pełny prompt A3 jest za blisko limitu: napisz o tym w rozmowie z Claude "
                    "(trzeba skrócić A3 albo zmienić ustawienia testu, a to decyzja zespołu).")
            return f"[BŁĄD: {e.rodzaj} {e.szczegoly[:150]}]"


def nowy_plik(r2, a3):
    """Plik pracowni rundy 3: kolumna A to A2 z rundy 2 (odpowiedzi skopiowane), kolumna B to A3."""
    r3 = copy.deepcopy(r2)
    r3["v"]["A"] = copy.deepcopy(r2["v"]["B"])
    r3["v"]["B"] = a3
    r3["test"] = {"pytania": [{"q": p["q"], "typ": p["typ"], "a": p["b"], "b": "", "w": "", "tagi": [], "uw": ""}
                              for p in r2["test"]["pytania"]],
                  "wybor": "", "wnioski": ""}
    return r3


def main():
    p = argparse.ArgumentParser(description="Runda 3 pracowni promptu: A2 (runda 2) kontra A3")
    p.add_argument("--dostawca", default=KONFIG["domyslny_dostawca"], choices=list(KONFIG["dostawcy"]))
    p.add_argument("--model", default=None, help="domyślnie model z rundy 2 (openai/gpt-oss-120b)")
    p.add_argument("--przerwa", type=float, default=62, help="sekundy przerwy między pytaniami")
    p.add_argument("--wynik", default=str(WYNIK), help="plik wynikowy (domyślnie testy/pracownia_promptu_Jakuby_A3.json)")
    p.add_argument("--zapisz-prompt", action="store_true", help="złóż prompty/prompt_A3.md z pól A3 i zakończ")
    p.add_argument("--sprawdz", action="store_true", help="tylko sprawdź zgodność pól i promptów")
    a = p.parse_args()
    r2 = json.loads(RUNDA2.read_text(encoding="utf-8"))

    if a.zapisz_prompt:
        a2_tekst = (PROMPTY / "prompt_A2.md").read_text(encoding="utf-8")
        a3_tekst = prompt_z_pol(pola_a3(r2["v"]["B"]), a2_tekst)
        (PROMPTY / "prompt_A3.md").write_text(a3_tekst, encoding="utf-8")
        (PROMPTY / "prompt_A3_pelny_do_testu.md").write_text(z_informacjami(a3_tekst, informacje_aktualne(r2)),
                                                            encoding="utf-8")
        print("Zapisano prompty/prompt_A3.md (z pól A3) i prompty/prompt_A3_pelny_do_testu.md (z aktualnego katalogu).")
        return
    a3, prompt = sprawdz(r2)
    print(f"Zgodność sprawdzona: pola A2 → prompt_A2.md, pola A3 → prompt_A3.md. Pełny prompt A3: {len(prompt)} znaków.")
    if a.sprawdz:
        return

    klucz = os.environ.get("DORADCA_KLUCZ", "").strip()
    if not klucz:
        sys.exit("Ustaw klucz w zmiennej DORADCA_KLUCZ (instrukcja na początku pliku).")
    d = KONFIG["dostawcy"][a.dostawca]
    url = os.environ.get("DORADCA_API_URL", d["url"])
    model = a.model or r2["v"]["B"]["ust"].get("model") or d["model"]

    plik = Path(a.wynik)
    r3 = json.loads(plik.read_text(encoding="utf-8")) if plik.exists() else nowy_plik(r2, a3)
    if r3["v"]["B"] != a3 and any(q["b"] and not q["b"].startswith("[BŁĄD") for q in r3["test"]["pytania"]):
        # odpowiedzi w pliku pochodzą z innej wersji A3: nie mieszamy ich z nową
        raise SystemExit(f"{plik.name} ma odpowiedzi innej wersji A3 niż obecna w prompty/prompt_A3.md.\n"
                         "Zachowaj go pod inną nazwą (np. z końcówką _v1) albo podaj nowy plik: --wynik testy/inny.json")
    r3["v"]["B"] = a3
    r3["v"]["A"]["ust"]["model"] = r3["v"]["B"]["ust"]["model"] = model
    zapisz = lambda: plik.write_text(json.dumps(r3, ensure_ascii=False, indent=1), encoding="utf-8")  # noqa: E731
    pytania = r3["test"]["pytania"]
    for j, p2 in enumerate(r2["test"]["pytania"]):  # kolumna A zawsze z rundy 2
        pytania[j]["a"] = p2["b"]
    do_zadania = [i for i, q in enumerate(pytania) if not q["b"] or q["b"].startswith("[BŁĄD")]
    print(f"Model {model}, {len(do_zadania)} pytań do zadania, przerwa {a.przerwa:g} s "
          f"(ok. {len(do_zadania) * (a.przerwa + 8) / 60:.0f} min).")
    for n, i in enumerate(do_zadania):
        if i == 10 and (not pytania[0]["b"] or pytania[0]["b"].startswith("[BŁĄD")):
            print("[A3] 11. pominięte: najpierw potrzebna odpowiedź A3 na pytanie 1")
            continue
        pytania[i]["b"] = zapytaj(url, klucz, model, wiadomosci(prompt, pytania, i, "b"))
        print(f"[A3] {i + 1:>2}. {pytania[i]['q'][:45]:<45} → {pytania[i]['b'][:70]}")
        zapisz()
        if n < len(do_zadania) - 1:
            time.sleep(a.przerwa)
    zapisz()
    print(f"\nGotowe: {plik}. Wczytajcie go na stronie pracowni (zakładka „Kreator”, przycisk „Wczytaj plik JSON”) "
          "i oceńcie odpowiedzi w zakładce „Test i wnioski”. Prowadząca chce zobaczyć co najmniej pytania 4, 8 i 9.")


if __name__ == "__main__":
    main()
