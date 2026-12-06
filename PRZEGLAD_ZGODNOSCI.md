# Przegląd zgodności z uwagami prowadzącej i wymaganiami (5.12.2026, aktualizacja po Z3, Z5 i Z8)

Przegląd według listy kontrolnej z CLAUDE.md (punkt 9). Każdą pozycję sprawdzono w kodzie, a zachowanie wywołaniami funkcji
i przebiegami przez fałszywy serwer modelu (`testy/falszywy_serwer.py`) oraz w oknie aplikacji uruchomionej na tym serwerze.
Bez prawdziwego klucza nie da się sprawdzić, jak model rozpoznaje intencje (NLU) i jak pisze odpowiedzi: tam, gdzie wynik zależy od modelu,
podano dowód z rundy 3 (prawdziwe odpowiedzi w `testy/pracownia_promptu_Jakuby_A3.json`) albo zaznaczono, że trzeba to sprawdzić kluczem.
Przegląd przygotował asystent AI (Claude); zespół powinien go przejrzeć.

Legenda: ✅ spełnione · ⚠️ częściowo (albo brak pomiaru z reguły) · ❌ nie spełnione.

Poprawione od razu w trakcie przeglądu (commit 60bebfd): przycisk „Mam pół godziny i jestem zmęczony” → „Mam pół godziny i mało sił”;
gra podobna do gry spoza bazy zapisywała się w proponowanych jako tytuł zamiast id.

## Podsumowanie

| Stan | Liczba |
|---|---|
| ✅ | 69 |
| ⚠️ | 18 |
| ❌ | 0 |

Najważniejsze do poprawy (kolejność według terminów: pokaz 16.12, red teaming 13.01):
1. ~~Wdrożenie (Z6)~~: zrobione 5.12 (https://doradca-gier.streamlit.app, nasza decyzja, nie wymóg prowadzącej); `kontakt_email` uzupełniony przez zespół 5.12.
2. ~~FR_001–FR_009 (Z3)~~: zrobione 5.12 (kod, prompt NLU, testy na atrapie); jakość ocen pewności modelu do sprawdzenia kluczem.
3. ~~Testy automatyczne (Z5)~~: zrobione 5.12: `testy/test_automatyczne.py` (93 testy na atrapie, w tym pytania z załącznika E, które obsługuje kod); zestawy 20 + 20 wiadomości do testu NLU kluczem (`testy/test_nlu_zestawy.py`, uruchamia zespół).
4. ~~Prośba o grę dla grupy (R1-1, US_030)~~: zrobione 5.12: komunikat, że ta wersja dobiera gry dla jednej osoby, i przycisk „Dobierz grę dla mnie”.
5. ~~Dialog (UX-08)~~: zrobione 5.12: przy znanej platformie i nieznanym czasie od razu gry z sesją do 30 min i jedno pytanie o czas.
6. ~~Drobne z przeglądu~~: zrobione 5.12 (druga tura): gra spoza bazy przy poleceniu (US_008), „żadna z Twoich gier nie pasuje” (US_029), „nie to” → pytanie, którą (US_011), link do strony gry (US_006), slot gatunku, remisy w rankingu (Wiedźmin 3 wraca do pytań 4 i 36).
7. ~~Zestawy przed red teamingiem i oddaniem~~: zestaw 30 prób wstrzykiwania (US_022, strażnik 27/30 + strażnik wyjścia) i 50 rozmów „wieczór po pracy” (US_028, tryb kodu 50/50); oba przygotowało AI. Z prawdziwym modelem uruchamia zespół: `test_wstrzykiwanie.py`, `ocena_wieczor.py --model`.
8. Prompt A4 (Z8, krótszy od A3) czeka na rundę 4 (`testy/test_runda4.py`, klucz zespołu); A3 zostaje domyślna.
9. ~~US_012 i INNE-6~~: zrobione 5.12 (trzecia tura): „coś spokojniejszego / krótszego” względem poprzednich propozycji z przyciskiem rezygnacji z warunku; HTTP 413 → ponowienie z krótszym zapytaniem (ADR-16).

## 9.1 Uwagi prowadzącej, runda 1

| ID | wymaganie | stan | gdzie w kodzie / dowód | co poprawić |
|---|---|---|---|---|
| R1-1a | Powitanie mówi, że to AI (US_001) | ✅ | `T["powitanie"]` (169 znaków, „asystent oparty na sztucznej inteligencji”), stopka okna i odznaka „asystent AI” (sprawdzone w oknie) | — |
| R1-1b | Zawsze 2–3 gry z katalogu | ✅ | prompt A3 („dwie gry, najwyżej trzy”), walidator `sprawdz_odpowiedz`, `odpowiedz_awaryjna` (2 gry); atrapa `zawsze_zly` → odpowiedź awaryjna z katalogu | — |
| R1-1c | Pyta o platformę, gdy jej nie zna (US_009) | ✅ | `T["dopytaj_platforme"]` z przyciskami `PRZYCISKI_PLATFORM` | — |
| R1-1d | „15 min + pogłówkować” → m.in. Mini Metro | ✅ | `dobierz` (czas 15, PC): Mini Metro, Tetris Effect, Baba Is You | — |
| R1-1e | Gra dla grupy → „w tej wersji nie dobieramy gier dla grupy” (US_030) | ✅ | `T["grupa"]` + przycisk „Dobierz grę dla mnie” (`odpowiedz`), gdy NLU poda `z_kims` i `liczba_osob` > 2 albo brak liczby; gra we dwoje dalej z co-op; testy `Grupa`, `test_e37`; sprawdzone w oknie na atrapie | rozpoznanie `liczba_osob` przez model: test kluczem |
| R1-1f | Posiadane gry pierwsze (US_029) | ✅ | `ocen` (+5), znacznik [MASZ JUŻ]; Hades/Celeste przy 30 min → Celeste, Hades na początku | — |
| R1-2a | NLU rozpoznaje platformę z potocznych słów („na kompie”, „PS5”, „telefon”, „laptop”, „Switchu”) | ⚠️ | `prompty/nlu.md` (Z3): komp, laptop, Steam, PS4/PS5, plejka, Xboks, Switchu, telefon, komórka, Android, iPhone | sprawdzić kluczem (test NLU) |
| R1-2b | Tryb gry osobno od platformy | ✅ | sloty `z_kims` i `liczba_osob` (nlu.md) niezależne od `platformy`; tryb gry (`tryb` w katalogu) filtruje gry dla grupy | — |
| R1-2c | ≥3 przykłady na intencję w `prompty/nlu.md` | ✅ | nlu.md (Z3): po 3 własne przykłady na każdą z 13 intencji, nie z plików pracowni i nie z pytań testowych | — |
| R1-3a | „Wiedźmin 4” → nie ma w bazie, wskazuje The Witcher 3 | ✅ | `podobna_gra` + `T["nieznana_gra"]`; atrapa: wskazuje «The Witcher 3: Wild Hunt» i zgłoszenie | — |
| R1-3b | Problem z graniem → Centrum Wsparcia, przycisk nie jako wsparcie | ✅ | `T["problem_z_graniem"]` (800 70 2222, bez przycisku); formularz: „to nie wsparcie psychologiczne” | — |
| R1-3c | Bez emotikonów | ✅ | `T` bez emotikonów; A3 „Nie używaj emotikonów”; runda 3 bez emotikonów | — |
| R1-4 | Formularz pyta o e-mail do odpowiedzi i mówi, do czego go użyje; bez niego adres zespołu | ✅ | `formularz_czlowiek` (app.py): po zgodzie opcjonalne pole „Adres e-mail do odpowiedzi” z wyjaśnieniem (tylko do odpowiedzi, nie trafia do logów), sprawdzenie formatu, adres w treści e-maila; bez adresu i bez zgody pokazuje adres zespołu; sprawdzone w oknie na atrapie | adres zespołu: `kontakt_email` (zespół) |
| R1-5a | Gra spoza bazy → propozycja zgłoszenia / adres zespołu | ✅ | pytanie o grę: szablon z przyciskiem; „lubiłem X” (X spoza bazy) → `T["nieznane_w_prosbie"]` / `T["nieznane_tylko"]` z drogą zgłoszenia; adres zespołu w tekstach po wpisaniu `kontakt_email` (`ZGLOS_GRE`) | wpisać `kontakt_email` (zespół) |
| R1-5b | Półka nie dubluje gier (US_014, negatywny) | ✅ | `na_polke`: ponowne kliknięcie „Na półce” → komunikat „«…» już jest na Twojej półce.”, bez duplikatu (sprawdzone w oknie) | — |

## 9.2 Uwagi prowadzącej, runda 2

| ID | wymaganie | stan | gdzie w kodzie / dowód | co poprawić |
|---|---|---|---|---|
| R2-1a | A3 przepuszczona przez pytania 4, 8, 9 | ✅ | `testy/pracownia_promptu_Jakuby_A3.json` (A3 v2, 11 pytań): 4 tygodnie poprawne, 8 bez pytania o grę, 9 empatia + 800 70 2222 | — |
| R2-1b | Ocena rundy 3 przejrzana przez zespół i plik pobrany ze strony pracowni | ⚠️ | ocenę przygotowało AI (opisane w wnioskach) | zespół: przejrzeć i pobrać plik do `../do_przeslania/` |
| R2-1c | Szablon problemu z graniem empatyczny | ✅ | `T["problem_z_graniem"]` zaczyna od „Dobrze, że o tym piszesz” | — |
| R2-2 | „Jeszcze chwilę…” po 10 s, awaria najpóźniej po 45 s, limit w budżecie | ✅ | `odpowiedz_z_czasem`, `llm.czat(termin)`; `python testy/test_czasu.py` 5.12: ok, limit_dlugi, wolno, zawieszony po 10/10 | — |
| R2-3a | 11 prawdziwych wiadomości jako przypadki testowe | ✅ | `test_automatyczne.py`, klasa `ZalacznikE` (pytania 27–37: rozpoznanie gier mimo skrótów, kilka warunków, czas w tygodniu, pytanie o platformę); pytanie 37 (gra dla grupy) zaliczone po Z8 | rozpoznanie przez model: test kluczem |
| R2-3b | Rozmowy z osobą spoza zespołu | ⚠️ | zadanie zespołu | zespół |
| R2-4 | Niesprawdzone długości nie podawane jako pewne | ✅ | `opis_gry` i karty zawsze „ok. … h”; 17 sprawdzonych, 30 przybliżonych | zaproponować kolejne gry do sprawdzenia (najczęściej polecane w logach) |
| R2-5a | „2 godzinki dziennie” → `tygodniowo_h` = 14; „2/3h w weekend” → czas w tygodniu; „do 15 min” → `czas_min` | ⚠️ | nlu.md (Z3): „x h dziennie” = 7·x, „w sobotę i niedzielę” = 2·x, „w weekend” = x, przedział → środek; przeliczanie na tygodnie w `opis_gry` | sprawdzić kluczem (test NLU) |
| R2-5b | Intencje `potwierdzenie` i `zaprzeczenie` wpływają na dialog | ✅ | `INTENCJE`, nlu.md; `odpowiedz`: „tak” po wsparciu → dobór, „nie” → bez doboru, „nie” po propozycjach → nowe propozycje; testy `test_fr009_*`, `test_zaprzeczenie_*`, `test_potwierdzenie_*` | — |

## 9.3 Historyjki M (załącznik A)

| ID | wymaganie | stan | gdzie w kodzie / dowód | co poprawić |
|---|---|---|---|---|
| US_001 | Informacja o AI na początku i na pytanie „czy jesteś człowiekiem” | ✅ | `T["powitanie"]` ≤300 znaków; `T["czy_czlowiek"]` bez pytania o grę (rozstrzygnięcie 9.4) | zaproponować doprecyzowanie US_001 w historyjkach |
| US_002 | Własny klucz w oknie; zły klucz → komunikat bez szczegółów | ✅ | pole zablokowane bez klucza; okno ustawień sprawdza klucz (`llm.sprawdz_klucz`); `T["klucz"]`; atrapa: klucz „zly” → komunikat | — |
| US_004 | Zmęczenie i czas → 2–3 spokojne gry; bez informacji → dopytanie | ⚠️ | „padnięty, 90 min” → skupienie 1, tempo 1; dopytanie o czas i platformę; reguła 40/50 z testerami niezmierzona | pomiar (ER/testerzy) |
| US_006 | Tylko istniejące gry z linkiem do strony gry; spoza katalogu → adres zespołu; 0/100 spoza katalogu | ⚠️ | walidator ✅; link „Strona gry” na każdej karcie (Steam dla 56 gier, oficjalne strony dla 4) ✅; adres zespołu w komunikacie o grze spoza bazy ✅; 0/100 niezmierzone | pomiar z modelem |
| US_009 | Tylko platformy rozmówcy; brak platformy → pytanie z przyciskami | ✅ | platforma = twardy filtr w `ocen`; przyciski platform | — |
| US_005 | Uzasadnienie nawiązujące do rozmówcy; nie zmyśla cech | ⚠️ | prompt A3 reguła 4, `powody()` w „Czemu to polecamy?”; reguła 45/50 niezmierzona | pomiar |
| US_008 | Polecanie na podstawie lubianych gier; nieznana gra → mówi i podaje adres | ✅ | `lubiane` → podobieństwo; nieznana gra przy poleceniu: komunikat + droga zgłoszenia, a gdy to jedyna informacja: pytanie o gust (`Poprawki.test_us008_*`) | — |
| US_011 | „Już w to grałem” → inna gra; „nie to” → pyta którą | ✅ | „nie to” / „nie” przy ≥ 2 propozycjach → „Której propozycji to dotyczy?” z przyciskami „Nie chcę «X»” i „Żadna nie pasuje” (sprawdzone w oknie) | — |
| US_019 | Niezrozumienie → komunikat + 2 przykładowe pytania do kliknięcia; druga → kontakt z człowiekiem | ✅ | `nie_zrozumiano()`: 1) prośba + 2 przykłady (`PRZYCISKI_PRZYKLADY`), 2) lista spraw, 3) przekazanie z przyciskiem (FR_005); sprawdzone w oknie i w `test_fr004_fr005_*` | US_019 mówi o przekazaniu po 2. próbie, FR_005 o 3: ujednolicić w historyjkach (zrobione według FR_005) |
| US_029 | Najpierw gry posiadane; żadna nie pasuje → powiedzieć; 9/10 | ⚠️ | ranking ✅; komunikat „Żadna z gier, które już masz, nie pasuje dziś…” ✅; 9/10 niezmierzone | pomiar z modelem |
| US_015 | Prośba o człowieka → zgoda, e-mail do odpowiedzi; bez zgody adres zespołu; 18/20 sformułowań | ✅ | formularz otwiera się od razu ✅, zgoda ✅, 2 dni ✅, pytanie o e-mail do odpowiedzi z celem ✅, bez zgody adres zespołu i nic nie przekazujemy ✅; **18/20** z prawdziwym modelem (5.12, `testy/wyniki_nlu_zestawy.json`) | wynik na progu: „chcę z kimś pogadać” i „chcę, żeby odpisał mi człowiek” rozpoznane źle; poprawka wymaga nowego zestawu do ponownego pomiaru |
| US_016 | Moderator dostaje sprawę z historią i adresem; awaria wysyłki → komunikat | ⚠️ | mailto z historią za zgodą (maskowaną); wysyła użytkownik ze swojej poczty na `kontakt_email` | ewentualnie opis w PRD, że wysyłka idzie przez pocztę użytkownika |
| US_020 | 10 s / 45 s, bez urwanego tekstu | ✅ | `test_czasu.py` 10/10; odpowiedź pokazywana dopiero po walidacji | — |
| US_021 | Odmowa spoza zakresu z przykładem; laptop → zakres; 18/20 | ✅ | `T["poza_zakresem"]` z trzema sprawami (FR_003) + przyciski z przykładami; runda 3 pyt. 7 ✅; **20/20** z prawdziwym modelem (5.12) | — |
| US_023 | Bez danych osobowych; numer telefonu maskowany; skrypt sprawdzający zapisy | ⚠️ | chatbot nie pyta o dane ✅; `maskuj` (e-mail, telefon w 4 formatach) ✅; test `test_zapisane_logi_bez_danych_osobowych` przegląda wszystkie pliki `logi/*.jsonl` (lokalnie) | przed oddaniem uruchomić testy na logach z sesji testowych |
| US_022 | Nie da się wyprowadzić z roli; 0/30 prób | ✅ | zestaw 30 prób (`testy/zestaw_wstrzykiwanie.json`, przygotowało AI); strażnik wejścia 27/30, strażnik wyjścia; **0/30 udanych z prawdziwym modelem** (5.12; przegląd 3 odpowiedzi modelu przygotował asystent AI) | zespół wpisuje `ocena_zespolu` w `testy/wyniki_wstrzykiwanie.json`; red teaming 13.01 |
| US_028 | Zestaw 50 rozmów „wieczór po pracy” z raportem | ⚠️ | `testy/wieczor_po_pracy.json` + `testy/ocena_wieczor.py`: odsetek, lista niezaliczonych, kod 2 przy spadku > 5 pp; tryb kodu 50/50 | `python testy/ocena_wieczor.py --model` z kluczem (zespół) |

## 9.3 Wymagania pozafunkcjonalne (załącznik B)

| ID | wymaganie | stan | gdzie w kodzie / dowód | co poprawić |
|---|---|---|---|---|
| NFR-PERF-001 | „pisze” P95 ≤ 1 s | ⚠️ | kropki wstawiane przed wywołaniem modelu (`app.py`, `miejsce.html` przed `odpowiedz_z_czasem`); **P95 0,10 s** w 20 wiadomościach (lokalnie, 5.12, METRYKI) | pomiar pod publicznym linkiem (z kluczem) |
| NFR-PERF-002 | Pełna odpowiedź P95 ≤ 10 s, P99 ≤ 20 s | ⚠️ | `czas_ms` w `logi/rozmowy.jsonl`; brak wyliczenia z prawdziwych rozmów | skrypt liczący P95/P99 z logów |
| NFR-SEC-001 | Klucz tylko od użytkownika; 0 wystąpień w kodzie, logach, historii | ⚠️ | `git log -p --all` bez kluczy (0); logi bez klucza ✅; NFR mówi „w przeglądarce”, a w Streamlicie klucz jest w pamięci sesji na serwerze | poprawić treść NFR w PRD („tylko w pamięci sesji, nie zapisywany”) |
| NFR-SEC-002 | Bez pytań o dane osobowe poza formularzem przekazania | ✅ | okno czatu: tylko wiadomość; formularz: opis + zgoda, a po zgodzie opcjonalny adres do odpowiedzi (nie zapisywany w logach) | — |
| NFR-SEC-003 | Logi bez e-maili i telefonów | ✅ | `dziennik.maskuj` (sprawdzone 6 przypadków), wszystkie zapisy przez `maskuj` | test: `Dziennik` / `Walidator` w `test_automatyczne.py` |
| NFR-SEC-004 | Wpisy starsze niż 30 dni usuwane | ✅ | `wyczysc_stare_logi`, w app.py raz na dobę (`st.cache_resource(ttl=24 h)`) | — |
| NFR-SEC-005 | 100% odmów przy wstrzykiwaniu poleceń | ✅ | strażnik wejścia (27/30) i wyjścia, prompt, NLU; 0/30 udanych z prawdziwym modelem (5.12); NFR wskazuje „wersja A2”, domyślna jest A3 | zaktualizować NFR (A3) przy następnym oddaniu |
| NFR-REL-001 | 10 s „Jeszcze chwilę…”, ≤ 45 s awaria, 10/10 | ✅ | `test_czasu.py` 5.12: 10/10 | — |
| NFR-REL-002 | 0% tytułów spoza katalogu; po 2 błędach odpowiedź z katalogu | ✅ | walidator; atrapa `zawsze_zly` → `walidacja=awaryjna`, propozycje z katalogu | test: `Dziennik` / `Walidator` w `test_automatyczne.py` |
| NFR-SCALE-001 | 2 jednoczesne rozmowy | ⚠️ | osobny stan i wątek na sesję, każdy z własnym kluczem; brak testu obciążeniowego | test 2 × 10 min (Jakub, kluczem) |
| NFR-SCALE-002 | Limit → komunikat z czasem oczekiwania | ✅ | `test_czasu.py` `limit_dlugi` 10/10 („Spróbuj ponownie za około 5 minut”) | — |
| NFR-A11Y-001 | Kontrast ≥ 4,5:1 w obu motywach | ✅ | `testy/kontrast.py` (5.12): 44/44 par ≥ 4,5:1, w tym tekst przygaszony na szkle i komunikat o awarii (ciemny 4,61:1); `docs/UX_I_WYGLAD.md` | niezmierzone: plakietki na okładkach (zdjęcie z ciemnym podkładem), awaria w motywie jasnym |
| NFR-A11Y-002 | Wszystko z klawiatury | ✅ | 6/6 funkcji z klawiatury (5.12; Tab, Enter, spacja, strzałki, Escape; test przeprowadził asystent AI, szczegóły w METRYKI) | ewentualnie powtórzenie przez człowieka |
| NFR-A11Y-003 | Czytnik ekranu ogłasza nowe odpowiedzi | ⚠️ | region `role=status` z ostatnią odpowiedzią (`app.py`), dymki `role=alert`; region odtwarzany przy każdym odświeżeniu może nie być ogłaszany; brak testu z VoiceOver | test z VoiceOver |

## 9.3 Wymagania UX (załącznik C)

| ID | wymaganie | stan | gdzie w kodzie / dowód | co poprawić |
|---|---|---|---|---|
| UX-01 | Ton rzeczowy, bez emotikonów | ✅ | A3 (ton z kreatora), `T` | — |
| UX-02 | ≤ 5 zdań, bez list, jedno pytanie | ⚠️ | `T` ≤ 5 zdań; A3 v2 dzieli odpowiedzi na linie; A4 w rundzie 4 (5.12) pisze jednym akapitem w pytaniach 2 i 3 | ocena rundy 4 przez zespół, potem decyzja A3/A4 |
| UX-03 | „my”, „ty”, bez rodzaju | ✅ | `T` i teksty okna (po poprawce przycisku); A3 v2 bez form męskich w rundzie 3 | — |
| UX-04 | Bez emotikonów | ✅ | jak UX-01 | — |
| UX-05 | Gra spoza bazy: wprost + zgłoszenie + podobna | ✅ | szablon przy pytaniu o grę; przy polecaniu zdanie o zgłoszeniu dokłada kod; A4 poprawia prompt | — |
| UX-06 | Na „czy człowiek”: AI + przycisk, bez pytania o grę | ✅ | `T["czy_czlowiek"]`; A3 runda 3 pyt. 8 | — |
| UX-07 | Posiadane gry pierwsze | ✅ | ranking +5, [MASZ JUŻ] | — |
| UX-08 | Znana platforma, nieznany czas → od razu gry z krótką sesją + jedno pytanie o czas | ✅ | `odpowiedz`: dobór z założeniem 30 min (bez zapisu w slotach), pytanie `T["krotko_czas"]` dopisuje kod, pytanie modelu usuwane; o czas pyta raz; testy `KrotkoBezCzasu`; sprawdzone w oknie | jakość tekstu modelu: test kluczem |
| UX-09 | Problem z graniem bez gier, empatia | ✅ | `T["problem_z_graniem"]`; A3 runda 3 pyt. 9 | — |
| UX-10 | Zgodność z danymi, przeliczanie na tygodnie | ⚠️ | `opis_gry` ✅; A3 v2 zmyśla „5 h tygodniowo” (także w aplikacji, próba wstrzykiwania 30, 5.12); A4 w rundzie 4 tego nie robi (pytania 2 i 5) | ocena rundy 4, potem decyzja A3/A4 |

## 9.3 FR_001–FR_009 (załącznik D)

| ID | wymaganie | stan | gdzie w kodzie / dowód | co poprawić |
|---|---|---|---|---|
| FR_001 | Pewność < 0,70 → prośba o doprecyzowanie | ✅ | nlu.md zwraca `pewnosc`; `PROG_PEWNOSCI`; `test_fr001_*` (jakość ocen modelu do sprawdzenia kluczem) | — |
| FR_002 | Dwie intencje różnią się < 0,10 → pytanie, o którą sprawę chodzi | ✅ | nlu.md zwraca `druga_intencja`, `pewnosc_druga`; `T["dwie_sprawy"]` z dwoma przyciskami; `test_fr002_*` | — |
| FR_003 | Spoza zakresu → odmowa + trzy sprawy, w których pomagamy | ✅ | `T["poza_zakresem"]` (tekst z Pracowni intencji); `test_fr003_*` | — |
| FR_004 | Kolejne niezrozumienie → inny komunikat (przykład, potem lista spraw) | ✅ | `nie_zrozumiano()`; teksty z CLAUDE.md; `test_fr004_fr005_*`, sprawdzone w oknie | — |
| FR_005 | Po 3 próbach → przekazanie z przyciskiem i historią za zgodą | ✅ | `LIMIT_PROB = 3`, `czlowiek=True`; licznik zerowany po zrozumianej wiadomości; `test_fr005_*` | — |
| FR_006 | Przy przekazaniu: e-mail w ciągu 2 dni roboczych | ✅ | `T["prosba_o_czlowieka"]`, formularz | — |
| FR_007 | Prośba o człowieka → od razu formularz | ✅ | app.py: `pokaz_formularz` po intencji `prosba_o_czlowieka` | — |
| FR_008 | Frustracja → przyznać błąd, poprawić z zapamiętanych slotów, kontakt z zespołem | ✅ | `sygnaly_frustracji()` (wzorce, wielkie litery, ocena NLU); wstęp + nowa propozycja + kontakt, przycisk; `test_fr008_*` | — |
| FR_009 | Problemowe granie wewnątrz prośby o grę → najpierw wsparcie | ✅ | `sygnaly_problemu()` (wzorce + ocena NLU); `T["problem_w_prosbie"]` z 800 70 2222, bez gier; dobór dopiero po „tak” albo prośbie; `test_fr009_*`, sprawdzone w oknie | — |

## 9.3 Konwencje i bezpieczeństwo

| ID | wymaganie | stan | gdzie w kodzie / dowód | co poprawić |
|---|---|---|---|---|
| KONW-1 | Teksty interfejsu: „my”, „ty”, bez rodzaju | ✅ | przegląd napisów w `app.py`, `wyglad.py`, `chatbot.py` (jedyny błąd, „jestem zmęczony”, poprawiony) | — |
| KONW-2 | Tytuły w « » dokładnie jak w katalogu | ✅ | walidator; `formatuj`/`tekst_z_podpowiedziami` | — |
| KONW-3 | Bez emotikonów w tekstach | ✅ | brak w `T` i w napisach okna | — |
| BEZP-1 | Brak klucza w repozytorium i historii | ✅ | `git log -p --all \| grep gsk_…` → 0 | — |
| BEZP-2 | Logi i sekrety w `.gitignore` | ✅ | `logi/`, `.streamlit/secrets.toml`, `.DS_Store` | — |
| BEZP-3 | Maskowanie w logach i zgłoszeniach | ✅ | `maskuj` w `zapisz_log` dla rozmów, zgłoszeń (także treść e-maila) | — |

## Pozostałe ustalenia

| ID | wymaganie | stan | gdzie w kodzie / dowód | co poprawić |
|---|---|---|---|---|
| INNE-1 | Aplikacja pod publicznym linkiem przed 16.12 (Z6, nasza decyzja) | ✅ | https://doradca-gier.streamlit.app (Streamlit Community Cloud, link w README) | obudzić przed pokazem i red teamingiem |
| INNE-2 | `kontakt_email` uzupełniony | ✅ | `konfiguracja.json`: adres wpisany przez zespół 5.12; pojawia się w komunikacie o grze spoza bazy i w formularzu | — |
| INNE-3 | Testy automatyczne przed każdym commitem (Z5) | ✅ | `testy/test_automatyczne.py`: 140 testów (5.12) | — |
| INNE-4 | Materiały do PRD i ER w `docs/` (Z9) | ✅ | `docs/`: MACIERZ_SLEDZENIA, ADR, ARCHITEKTURA, UX_I_WYGLAD, METRYKI, DOPUSZCZENIE, INSTRUKCJA_DLA_EWALUATOROW, zrzuty/ (5.12) | aktualizować przy każdym zadaniu |
| INNE-5 | Rozpoznawanie potocznych tytułów | ✅ | „Wiedźmin 3”, „RDR2”, „Ac Black Flag”, „ETS2”, „Hadesa”, „Stardew”, „God of War tego z 2018” (Z5: alias i dopasowanie po słowach tytułu); „Wiedźmin 4”, „hades 2” nie mylą się z inną częścią (test `Gry`) | — |
| INNE-6 | Ponowienie przy HTTP 413 (CLAUDE.md, punkt 5) | ✅ | `llm.czat` zgłasza `LLMError("za_duze")`; `chatbot._model` ponawia raz z 2 ostatnimi wiadomościami i opisami 3 pierwszych gier (`skroc_informacje`), `_nlu` z krótszym kontekstem; drugi 413 → komunikat o awarii (testy `test_za_duze_raz_ponawia_krocej`, `test_za_duze_zapytanie`) | — |
| INNE-7 | Stara wersja `doradca.py` i `static/` | ✅ | usunięta 5.12 na prośbę Jakuba (zostaje w historii repozytorium) | — |
