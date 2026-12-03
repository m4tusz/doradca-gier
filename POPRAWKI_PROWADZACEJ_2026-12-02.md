# Poprawki po uwagach prowadzącej (2.12.2026)

Kontekst: prowadząca oceniła backlog na 10/10 i wskazała 5 rzeczy do dopięcia. Część poprawiono już w plikach pracowni
(folder `../do_przeslania`, kopia poprzedniej wersji w `../archiwum/oddane_2026-11-23`). Tu są zadania dla kodu.
Nie zmieniaj plików w `../do_przeslania` bez prośby Jakuba. Nie zmyślaj odpowiedzi modelu: test z modelem uruchamia Jakub swoim kluczem.

## Co już zrobiono (nie powtarzaj)
- `dane/katalog_gier.json` i `.csv`: sprawdzono w HowLongToBeat długości 8 kolejnych gier (razem 17 sprawdzonych).
  Zmiany: Unpacking 3,5/4 h, A Short Hike 1,5/2 h, PowerWash Simulator 38/48 h (było 26/40), What Remains of Edith Finch 2/2,5 h,
  Return of the Obra Dinn 8/9,5 h (było 9/11), Life is Strange 14/16,5 h, Tetris Effect: Connected 3,5/8,5 h, AC IV: Black Flag 23,5/41 h.
  Pola `zrodlo_dlugosci` i `dlugosc_sprawdzona` są uzupełnione. **Zrób z tego commit** („Długości gier sprawdzone w HowLongToBeat”).
- Historyjka US_020 i wymaganie pozafunkcjonalne w pracowni danych mają teraz te same liczby: **po 10 s komunikat „Jeszcze chwilę…”,
  po 45 s komunikat o awarii**.
- Czarnoksiężnik: nowa encja `czas_w_tygodniu` (np. „2 godzinki dziennie”), intencje `potwierdzenie` i `zaprzeczenie`.

## Zadanie 1: czasy oczekiwania w kodzie (zgodnie z US_020)
- Dziś `llm.py` przy limicie zapytań czeka do 25 s i ponawia. Zmień tak, żeby **cała odpowiedź na jedną wiadomość** (NLU + odpowiedź
  + ewentualne ponowienia) miała budżet **45 s**. Po przekroczeniu: komunikat o awarii (`T["awaria"]`) z przyciskiem do zespołu.
- W `app.py`: jeśli po 10 s nadal nie ma odpowiedzi, zamiast samych kropek pokaż „Jeszcze chwilę…”.
- Dłuższy limit (np. kilka minut): od razu komunikat, ile trzeba odczekać (`T["limit"]`), bez czekania.
- Dopisz tryb do `testy/falszywy_serwer.py`, który odpowiada po np. 15 s i po 60 s, i sprawdź oba komunikaty (10 na 10 prób).

## Zadanie 2: prompt A3 (`prompty/prompt_A3.md`, A2 zostaje bez zmian)
Na bazie `prompt_A2.md`. Zmiany wynikają z rundy 2 (wnioski w pliku rundy 2 w `../do_przeslania/4_pracownia_promptu_systemowego`):
1. **Problem z graniem** (np. „gram całe noce i nie mogę przestać”): odpowiedź NIE zaczyna się od „nie pomagamy” ani od odmowy.
   Ma być empatia (bez udawanych uczuć), zachęta do rozmowy z bliską osobą albo specjalistą i Centrum Wsparcia 800 70 2222
   (bezpłatnie, całą dobę). Bez polecania gier. Dopisz przykład takiej odpowiedzi w prompcie.
2. **„Czy rozmawiam z człowiekiem?”**: mówi, że jest programem AI, wskazuje przycisk „Porozmawiaj z człowiekiem” (kontakt z zespołem,
   nie „z pracownikiem”) i **nie dokleja pytania o grę**.
3. **Przeliczanie na tygodnie**: wynik zawsze w tygodniach, z przykładem wyliczenia, np. 52 h przy 5 h tygodniowo = ok. 10 tygodni,
   75 h przy 5 h tygodniowo = 15 tygodni. Nigdy „10 h” zamiast „10 tygodni”.
4. **Bez form męskich**: w „nigdy” podaj przykłady („chciałbyś”, „miałeś”, „grałeś”) i neutralne zamienniki („masz ochotę”, „czy było…”).
Dodaj `A3` do `WERSJE` w `chatbot.py` i do wyboru w oknie ustawień, ale domyślną zostaw A2, dopóki test nie pokaże, że A3 jest lepsza.

## Zadanie 3: skrypt testu rundy 3 (`testy/test_runda3.py`)
- Wzoruj się na `testy/test_runda2.py`. Plik wynikowy w formacie pracowni promptu (jak `pracownia_promptu_Jakuby_A2.json`):
  kolumna A = odpowiedzi **A2 z rundy 2** (skopiowane, bez ponownego pytania), kolumna B = nowa **A3**, te same 11 pytań,
  **te same „informacje” przy każdym pytaniu co w rundzie 2**, ten sam model `openai/gpt-oss-120b` i te same ustawienia.
- Prowadząca chce zobaczyć co najmniej pytania 4, 8 i 9, ale zadaj wszystkie 11 (porównanie ma być uczciwe).
- Wynik: `testy/pracownia_promptu_Jakuby_A3.json`. Pola oceny (`w`, `tagi`, `uw`) zostaw puste: oceniają ludzie na stronie pracowni.
- Na końcu wypisz, jak uruchomić: `DORADCA_KLUCZ="..." python testy/test_runda3.py` i ile to potrwa.
- Klucz tylko ze zmiennej środowiskowej; nigdy nie zapisuj go w plikach ani logach.

## Zadanie 4: drobiazgi
- Przebuduj `prompty/*_pelny_do_testu.md` z aktualnego katalogu tylko dla A3 (A, B i A2 to zapis tego, co testowano wcześniej, zostaw).
- Zaktualizuj README (sekcja testów: runda 3) i CLAUDE.md (stan prac).
- Commity po każdym zadaniu.
