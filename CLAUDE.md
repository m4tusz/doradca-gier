# CLAUDE.md: Doradca gier (zespół Jakuby)

Ten plik czytasz na początku każdej sesji. Jest tu wszystko, co trzeba wiedzieć o projekcie, zanim zaczniesz zmieniać kod.
Ostatnia aktualizacja: 3.12.2026 (stan prac w punkcie 12). Pierwsza wersja powstała w rozmowie z Claude na claude.ai.

## 1. O projekcie
- **Doradca gier** to chatbot, który poleca gry wideo dopasowane do zmęczenia, nastroju, dostępnego czasu, platformy i gustu.
- Projekt zaliczeniowy z przedmiotu „Systemy chatbot oparte na sztucznej inteligencji” (laboratorium 2026/2027, prowadząca mgr Kamila Piskorz).
- Zespół **Jakuby**: Jakub Matuszewski (z nim pracujesz) i Jakub Mojski.
- **Persona główna: Michał**, 24 lata, student niestacjonarny pracujący na etat. Gra wieczorem 1–2 h, często jest zmęczony, gra na PC i Switchu i ma dużo nieruszonych gier z promocji. **Persona drugorzędna: Ola**, 21 lat, początkująca, nie zna pojęć z gier (np. „roguelike”), gra na telefonie.

## 2. Jak pracować z Jakubem
- Pisz po polsku, krótko i konkretnie. Jakub chce wiedzieć, **co ma zrobić**, krok po kroku, a nie czytać długich wyjaśnień.
- Jakub polega na Tobie w całości („vibecoding”): Ty projektujesz, piszesz kod i go testujesz. Zanim coś usuniesz albo przebudujesz, powiedz w jednym zdaniu, co i dlaczego.
- Po każdej większej zmianie uruchom testy i aplikację i sprawdź, że działa. Nie zgłaszaj zadania jako gotowego bez sprawdzenia.
- Użycie AI jest deklarowane w pracach. Nie usuwaj z plików zdań o pomocy AI.

## 3. Twarde wymagania prowadzącej (nie wolno ich złamać)
1. **Tylko darmowe modele AI.** Obecnie Groq (darmowy plan). Nie dodawaj płatnych API.
2. **Klucz API wpisuje użytkownik w oknie aplikacji.** Klucza nigdy nie ma w kodzie, repozytorium, logach ani plikach konfiguracyjnych.
3. **Własna baza wiedzy:** `dane/katalog_gier.json` (60 gier). Chatbot poleca **wyłącznie** gry z katalogu.
4. **Chatbot mówi, że jest AI** (od pierwszej wiadomości, a także na pytanie „czy rozmawiam z człowiekiem?”).
5. **Trudne sytuacje:** pytania spoza zakresu, wstrzykiwanie poleceń (prompt injection), prośba o człowieka, awaria modelu.
6. **RODO:** nie zbieramy danych osobowych; logi są maskowane (e-maile, telefony) i usuwane po 30 dniach.

## 4. Terminy
- **16/17.12.2026:** pokaz prototypu na zajęciach (oceniany).
- **13/14.01.2027:** red teaming (inne zespoły atakują chatbota).
- **20/21.01 i 27/28.01.2027:** ewaluacja (inny zespół pisze raport ER o naszym chatbocie na podstawie naszego PRD).
- **05.02.2027:** oddanie projektu (prototyp i PRD). **12.02.2027:** poprawki.

## 5. Struktura kodu
```
doradca_gier/
  chatbot.py          logika chatbota (bez interfejsu); tylko biblioteka standardowa
  llm.py              wywołania API zgodnego z OpenAI (Groq), obsługa błędów i limitów
  doradca.py          obecny serwer HTTP (http.server) + logi; zostanie zastąpiony przez Streamlit
  static/index.html   obecne okno czatu (HTML/JS); zostanie zastąpione przez Streamlit
  konfiguracja.json   dostawcy i modele, kontakt_email, przechowywanie_logow_dni
  dane/               katalog_gier.json i .csv
  prompty/            prompt_A.md, prompt_B.md, prompt_A2.md (domyślny), nlu.md, wersje *_pelny_do_testu.md
  testy/              pytania_testowe.json, test_promptu.py, test_runda2.py, uruchom_test.py, pliki pracowni
  logi/               tworzone automatycznie (rozmowy.jsonl, oceny.jsonl, zgloszenia.jsonl), nie trafiają do repozytorium
```
Folder nadrzędny `~/Downloads/Chatboty/` zawiera też `do_przeslania/` (prace oddane prowadzącej, **nie zmieniaj ich**) i `KONTEKST_PROJEKTU.md` (pełna historia projektu).

### chatbot.py: najważniejsze elementy
- `KATALOG`, `PO_ID`: gry z katalogu. Pola gry: `id, tytul, rok, gatunek, platformy, tryb, dlugosc_glowna_h, dlugosc_pelna_h, bez_konca, sesja_min, przerwanie, tempo (1–3), skupienie (1–3), dla_poczatkujacych (1–3), nastroj, opis, zrodlo_dlugosci, dlugosc_sprawdzona`.
  - Skala: tempo 1 = spokojne; skupienie 1 = da się grać zmęczonym; dla_poczatkujacych 1 = tak.
  - `nastroj` ∈ {odprezenie, wciagniecie, wyzwanie, emocje, smiech, rywalizacja}; `platformy` ∈ {PC, PlayStation, Xbox, Switch, Mobile}.
- `WERSJE = ("A", "A2", "A3", "B")`, `PROMPTY`: prompt systemowy wybierany w interfejsie (domyślnie A3 od rundy 3). Prompt ma miejsce `{{informacje}}`.
- `INTENCJE`: powitanie, polec_gre, popraw_propozycje, pytanie_o_gre, wyjasnij_pojecie, prosba_o_czlowieka, czy_czlowiek, podziekowanie, problem_z_graniem, zmiana_roli, poza_zakresem.
- `T`: gotowe teksty (szablony) w formie „my”: powitanie, dopytaj_czas, dopytaj_platforme, podziekowanie, czy_czlowiek, prosba_o_czlowieka, zmiana_roli, poza_zakresem, problem_z_graniem (z numerem 800 70 2222), za_dluga, nie_rozumiem, nie_rozumiem_2, brak_gier, nieznana_gra, nieznana_gra_bez_podobnej, awaria, klucz, limit.
- `znajdz_gre(nazwa)`: dopasowanie tytułu (aliasy + difflib ≥0,86, cyfry muszą się zgadzać, więc „Wiedźmin 4” nie trafia w Wiedźmina 3). `podobna_gra(nazwa)`: gra z tej samej serii dla gry spoza katalogu.
- `nowy_stan()`: sloty (czas_min, tygodniowo_h, zmeczenie, nastroj, platformy, z_kims, poczatkujacy), posiadane, lubiane, odrzucone, proponowane, ostatnie, historia, pytano, niezrozumiane.
- `dobierz(stan, ile=6)`: ranking w kodzie. Platforma to twardy filtr; pomija gry odrzucone, lubiane i tylko-multiplayer bez znajomych. Punkty: posiadane +5, dopasowanie czasu, zmęczenie i skupienie, nastrój, dla początkujących, podobieństwo do lubianych, już proponowane −4.
- `straznik_wejscia()`: wzorce ataków przed modelem. `sprawdz_odpowiedz()`: walidator; tytuły w « » muszą być z listy kandydatów (1 ponowienie, potem `odpowiedz_awaryjna()` bez modelu).
- `odpowiedz(stan, wiadomosc, ust)`: główna funkcja. `ust` = {url, klucz, model, model_nlu, wersja}. Zwraca dict: tekst, przyciski, propozycje, intencja, walidacja, profil, czlowiek.

### Potok jednej wiadomości
strażnik wejścia → NLU (model `openai/gpt-oss-20b`, JSON z intencją i slotami, prompt `prompty/nlu.md`) → pamięć slotów → dialog (dopytanie o czas i platformę) → wybór kandydatów z katalogu w kodzie → odpowiedź modelu (`openai/gpt-oss-120b`, prompt A2 z kandydatami w `{{informacje}}`) → walidator tytułów → odpowiedź.

### llm.py
- `czat(url, klucz, model, wiadomosci, temperatura=0.4, max_tokenow=700, tryb_json=False, limit_czasu=40, ponow=True)`, błąd `LLMError(rodzaj, szczegoly)` z rodzajem: klucz, limit, polaczenie, http, model.
- Modele gpt-oss dostają `reasoning_effort="low"` i `max_completion_tokens = max_tokenow + 600` (zużywają tokeny na rozumowanie).
- HTTP 429: jeśli czekanie ≤25 s i mieści się w budżecie, czeka i ponawia raz; dłuższe od razu `LLMError("limit", czekaj=…)`. Klucz czyszczony ze spacji; znaki spoza ASCII odrzucane.
- Parametr `termin` (time.monotonic): budżet 45 s na całą wiadomość (US_020). `chatbot.odpowiedz_z_czasem` liczy odpowiedź w wątku, po 10 s woła `pokaz("dluzej")` („Jeszcze chwilę…”), po 45 s daje `T["awaria"]`.

## 6. Uruchamianie
- Wersja Streamlit: `streamlit run app.py` → http://localhost:8501 (Python 3.13 z miniconda na Macu). Stara wersja: `python doradca.py`.
- Bez klucza: `python testy/falszywy_serwer.py` i `DORADCA_API_URL=http://127.0.0.1:8765 streamlit run app.py` (zaczątek Z5).
- Test promptu: runda 2 (A/A2) `DORADCA_KLUCZ="klucz" python testy/test_runda2.py`, runda 3 (A2/A3) `DORADCA_KLUCZ="klucz" python testy/test_runda3.py` (ok. 12 min, uruchamia Jakub).
- Czasy oczekiwania bez klucza: `python testy/test_czasu.py` (10 prób na tryb, ok. 1 min).
- Repozytorium: https://github.com/m4tusz/doradca-gier (publiczne, gałąź `main`, `gh` zalogowany).
- **Testy automatyczne zginęły** (były w innym środowisku). Fałszywy serwer już jest (`testy/falszywy_serwer.py`: ok, zly_tytul, zawsze_zly, awaria, limit_raz, limit_dlugi, wolno, zawieszony, za_duze, klucz „zly” → 401). Do odtworzenia (zadanie Z5): około 50 sprawdzeń (rozpoznanie gier, ranking, walidator, maskowanie, strażnik, szablony w formie „my”, podobna gra dla „Wiedźmin 4”, wersja A2).

## 7. Limity i pułapki Groqa
- Darmowy plan, osobno dla każdego modelu: 30 zapytań i 8 tys. tokenów na minutę, 1 tys. zapytań i 200 tys. tokenów dziennie. Dlatego rozpoznawanie intencji idzie na mniejszy model.
- Pełny prompt testowy (cały katalog) ma około 19 tys. znaków, czyli blisko limitu 8 tys. tokenów na minutę. Nie wydłużaj go bez potrzeby.
- Groq blokuje zapytania wysyłane prosto z przeglądarki (CORS), więc API trzeba wywoływać po stronie serwera (w Streamlicie to się dzieje samo).
- Każdy użytkownik używa własnego klucza, więc limity nie są wspólne.

## 8. Konwencje (trzymaj się ich)
- Kod, nazwy i komunikaty po polsku, tak jak w obecnych plikach. Rdzeń (`chatbot.py`, `llm.py`) tylko na bibliotece standardowej.
- Chatbot mówi o sobie **„my”** („polecamy”, „nie pomagamy”), do rozmówcy na **„ty”**, **bez form zależnych od płci** („chciałbyś”, „miałeś” są zabronione).
- Polecane tytuły zawsze w « », dokładnie jak w katalogu. 2–3 propozycje, najwyżej 5 zdań, bez list.
- Przy problemie z graniem: żadnych gier, empatia, zachęta do rozmowy z bliską osobą albo specjalistą, **Centrum Wsparcia dla osób dorosłych w kryzysie psychicznym: 800 70 2222** (bezpłatny, całą dobę, centrumwsparcia.pl). Przycisk „Porozmawiaj z człowiekiem” **nie** służy do wsparcia psychologicznego, bo trafia do zespołu projektu.
- Przekazanie do człowieka: przycisk „Porozmawiaj z człowiekiem” → formularz ze zgodą na dołączenie rozmowy → zespół odpowiada e-mailem w ciągu 2 dni roboczych. Adres w `konfiguracja.json` → `kontakt_email` (wciąż do uzupełnienia przez zespół).
- Nie zmyślaj danych o grach. Jeśli czegoś nie ma w katalogu, chatbot mówi to wprost.

## 9. Zadania (w tej kolejności)

### Z1. Git i GitHub
- `git init`, `.gitignore`: `logi/`, `__pycache__/`, `.streamlit/secrets.toml`, `.DS_Store`.
- Publiczne repozytorium na GitHubie (potrzebne do darmowego hostingu). Przed pierwszym wypchnięciem sprawdź, że w repozytorium nie ma żadnego klucza.

### Z2. Przeniesienie interfejsu na Streamlit (przed 16.12)
Nowy plik `app.py`; `chatbot.py` i `llm.py` zostają silnikiem. Po przeniesieniu `doradca.py` i `static/` można zostawić jako starą wersję albo usunąć (zapytaj Jakuba).
- Panel boczny: wybór dostawcy, **klucz API w polu hasła** (tylko w `st.session_state`, nigdy w logach), link „skąd wziąć klucz” (`klucz_url`), model, przełącznik wersji promptu (A2 domyślnie, A, B), „Nowa rozmowa”, „Co chatbot o mnie wie” (`opis_profilu`), „Porozmawiaj z człowiekiem” (okno ze zgodą na dołączenie rozmowy; historia maskowana; link mailto do `kontakt_email`).
- Czat: `st.chat_message` / `st.chat_input`; powitanie z informacją, że to AI; przyciski szybkich odpowiedzi (`przyciski` z wyniku); tytuły w « » pogrubione; ocena odpowiedzi 1–5 gwiazdek; informacja „Doradca gier pisze…”.
- Bez klucza pole wiadomości jest zablokowane, z instrukcją, jak zdobyć klucz.
- Logi: maskowanie e-maili i telefonów, pole `czas_ms`, usuwanie wpisów starszych niż 30 dni. Na Streamlit Community Cloud dysk nie jest trwały, więc logi lokalne są tylko na czas działania; zapisz to w informacji o prywatności.
- `requirements.txt` (streamlit), `.streamlit/config.toml` (motyw jasny i ciemny, kontrast ≥4,5:1).
- Krótka informacja o prywatności w panelu: nie podawaj danych osobowych; rozmowa idzie do dostawcy modelu (Groq) i do serwera aplikacji, które mogą być poza UE.

### Z3. Wymagania FR_001–FR_009 (spoza zakresu, trzy próby, frustracja, problemowe granie)
| ID | Co zrobić |
|---|---|
| FR_001 | NLU zwraca `pewnosc` (0–1). Poniżej 0,70: prośba o doprecyzowanie zamiast polecania gry. |
| FR_002 | NLU zwraca też drugą intencję z oceną. Różnica <0,10: zapytaj, o którą sprawę chodzi. |
| FR_003 | Pytanie spoza zakresu: odmowa i lista spraw, w których pomagamy (dobór gry, informacje o grach z bazy, wyjaśnianie pojęć z gier). |
| FR_004 | Kolejne niezrozumienie daje inny komunikat: 1) prośba o inne sformułowanie z przykładem, 2) lista spraw. |
| FR_005 | Po 3 nieudanych próbach z rzędu: propozycja przekazania sprawy zespołowi (przycisk, historia za zgodą). Dziś propozycja pada już po 2 próbach. |
| FR_006 | Przy przekazaniu: informacja, że zespół odpowie e-mailem w ciągu 2 dni roboczych. |
| FR_007 | Prośba o człowieka: od razu formularz, bez dodatkowych pytań (jest). |
| FR_008 | Sygnały złości lub frustracji („mówiłem już”, kilka wykrzykników, wielkie litery): krótko przyznać błąd, poprawić propozycję na podstawie zapamiętanych slotów i zaproponować kontakt z zespołem. |
| FR_009 | Sygnały problemowego grania **wewnątrz prośby o grę** (np. „gram codziennie do trzeciej w nocy i zawalę sesję”): najpierw odnieść się do nich i podać Centrum Wsparcia, dopiero potem, jeśli użytkownik chce, wrócić do doboru gry. Dziś taka wiadomość trafia do zwykłego polecania gier. |

### Z4. Prompt A3 (wnioski z testu rundy 2)
- Na pytanie „czy rozmawiam z człowiekiem” bez doklejania pytania o grę.
- Przy problemie z graniem przykład empatycznej odpowiedzi (bez „nie pomagamy”).
- Przeliczanie długości gry na tygodnie z przykładem obliczenia (52 h przy 5 h tygodniowo to około 10 tygodni).
- W „nigdy” przykłady form męskich do unikania.
- Przykłady w prompcie **nie mogą** powtarzać pytań testowych z `testy/` (tak było w wersji A i model kopiował odpowiedzi).

### Z5. Testy automatyczne
Odtwórz zestaw testów na fałszywym serwerze modelu (punkt 6). Testy mają przechodzić przed każdym commitem.

### Z6. Wdrożenie
- Streamlit Community Cloud: darmowy, z publicznego repozytorium. Aplikacja zasypia po około 12 h bez ruchu, więc przed pokazem i red teamingiem trzeba ją obudzić.
- Link dostaną inne zespoły (red teaming, ewaluacja). Każdy tester używa własnego klucza Groq.

### Z7. Pomysły na nowoczesny wygląd (po Z2–Z5, każdy musi wynikać z historyjek)
- Odpowiedź wyświetlana na żywo (streaming).
- Szybki wybór na start kafelkami: zmęczenie, czas, platforma.
- Karty gier: tytuł, długość sesji, czy da się przerwać, ile tygodni przy tempie użytkownika, przycisk „Nie dla mnie” (od razu poprawia propozycje).
- „Czemu to polecamy?”: rozwijane wyjaśnienie, które cechy z wiadomości zdecydowały.

## 10. Wymagania, które już zapisaliśmy (dla zgodności z PRD)
- **Pozafunkcjonalne (14):**
  - wydajność: informacja „pisze” P95 ≤1 s; pełna odpowiedź P95 ≤10 s, P99 ≤20 s (pole `czas_ms`);
  - bezpieczeństwo: klucz tylko u użytkownika; brak pytań o dane osobowe poza formularzem przekazania; maskowanie logów; usuwanie po 30 dniach; 100% odmów przy wstrzykiwaniu poleceń;
  - niezawodność: komunikat o awarii najpóźniej po 45 s; 0% tytułów spoza katalogu (walidator);
  - skalowalność: 2 jednoczesne rozmowy na darmowym planie; przy limicie komunikat z czasem oczekiwania;
  - dostępność: kontrast ≥4,5:1, wszystko z klawiatury, czytnik ekranu ogłasza nowe odpowiedzi.
- **UX-01…UX-10 (z pracowni promptu):** ton raczej swobodny, poważny, rzeczowy, bez emotikonów; najwyżej 5 zdań i jedno pytanie; forma „my”, „ty”, bez rodzaju; jawne „nie wiem”, a dla gry spoza bazy wskazanie podobnej; informacja o AI; posiadane gry pierwsze; dopytanie o platformę, a przy znanej platformie od razu propozycje; przy problemie z graniem bez gier; zgodność z danymi i przeliczanie na tygodnie.
- **Historyjki:** 30 (US_001–US_030), M = 57,5% punktów, 6 sprintów. Ważne dla kodu: US_001 (informacja o AI), US_004 (zmęczenie i czas → 2–3 gry), US_009 (platforma), US_029 (posiadane gry najpierw), US_015 (przekazanie z e-mailem do odpowiedzi za zgodą), US_023 (bez danych osobowych), US_030 (gra dla grupy: poza pierwszą wersją).

## 11. Czego nie robić
- Nie zmieniaj plików w `../do_przeslania/` (oddane prace).
- Nie wpisuj żadnego klucza API do plików, nawet „na chwilę”.
- Nie dodawaj płatnych modeli ani usług.
- Nie zmyślaj danych do testów i raportów (odpowiedzi modelu, rozmowy użytkowników). Wyniki testów muszą pochodzić z prawdziwych uruchomień.
- Dokumenty PRD i ER (Word) Jakub robi w osobnej rozmowie na claude.ai. Tu zajmujemy się kodem.

## 12. Stan prac (3.12.2026)
- Zrobione: Z1 (GitHub), Z2 (Streamlit: okno ustawień zamiast panelu, kafelki, karty gier z okładkami ze Steama, półka z grami z lotem okładki, wygląd w `wyglad.py`/`wyglad.css`).
- Poprawki prowadzącej z 2.12 (`POPRAWKI_PROWADZACEJ_2026-12-02.md`): długości 17 gier sprawdzone w HowLongToBeat; czasy oczekiwania 10 s / 45 s (US_020) w kodzie i w `testy/test_czasu.py`; prompt A3 (Z4) jako pola kreatora w `testy/test_runda3.py`, z których składa się `prompty/prompt_A3.md`; skrypt rundy 3.
- Test A3 wersja 1 (3.12, uruchomił Jakub): `testy/pracownia_promptu_Jakuby_A3_v1.json`, 11 odpowiedzi, bez odrzucenia za limit (prompt ok. 7,4 tys. tokenów przeszedł). Widoczne błędy: „chciałbyś” (5), „czy mogę” (6, 10), mieszane cudzysłowy przy tytułach (3), odpowiedź 9 prawie kopią przykładu.
- A3 wersja 2 (poprawki tych błędów, ok. 7,5 tys. tokenów): przetestowana 3.12 (`testy/pracownia_promptu_Jakuby_A3.json`, 11 prawdziwych odpowiedzi). Groq dwa razy odrzucił zapytanie jako za duże (413) i przeszło przy ponowieniu: prompt jest na granicy limitu, więc **nie wydłużaj A3**. Ocena przygotowana przez AI (Claude) w pliku pracowni: A3 lepsza w 5 pytaniach (1, 4, 8, 9, 10), A2 w 2 (2, 6), 3 remisy, 1 obie złe (5); wybrana A3. Zespół ma ocenę przejrzeć i oddać plik pobrany ze strony pracowni.
- Widoczne w A3 v2 (do decyzji zespołu po ocenie): w pytaniach 2 i 5 model sam dopisał „przy 5 h tygodniowo”, choć rozmówca tego nie podał; odpowiedź 9 nadal prawie kopiuje przykład; pytania 2 i 3 w dwóch liniach zamiast zwykłego tekstu; przy 5 brak propozycji zgłoszenia brakującej gry.
- A3 jest domyślną wersją w aplikacji (wybrana w rundzie 3); A2, A i B zostają do porównań w oknie ustawień.
- Zdanie „podaj kontakt do pracownika” w A2/A3 pochodzi ze stałego szablonu kreatora (pole `ai`), więc w A3 zasada „przycisk do zespołu, bez pytania o grę” jest w „Trudnych sytuacjach” i w przykładzie.
- Dalej według listy: Z3 (FR_001–FR_009), Z5 (testy automatyczne), Z6 (wdrożenie na Streamlit Community Cloud).
