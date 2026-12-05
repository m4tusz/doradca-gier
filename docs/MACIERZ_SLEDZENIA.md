# Macierz śledzenia wymagań (materiał do PRD 6.4 i ER 3.1)

Stan na 5.12.2026. Każde wymaganie: gdzie jest w kodzie, który test je sprawdza i jaki ma stan. Aktualizujemy przy każdej zmianie.
Stany jak w `PRZEGLAD_ZGODNOSCI.md`: ✅ spełnione i sprawdzone · ⚠️ częściowo albo bez pomiaru reguły liczbowej · ❌ brak · — poza tą wersją.
Przygotował asystent AI (Claude) na podstawie kodu i testów; zespół powinien przejrzeć.

Skróty testów:
- **TA** = `testy/test_automatyczne.py` (atrapa modelu, bez klucza, uruchamiane przed każdym commitem; podana klasa albo test),
- **TC** = `testy/test_czasu.py` (10 prób na tryb),
- **TN** = `testy/test_nlu_zestawy.py` (prawdziwy model, klucz zespołu),
- **TP** = pracownia promptu, `testy/test_runda3.py` (prawdziwy model, 11 pytań),
- **K** = `testy/kontrast.py`, **RL** = `testy/raport_logow.py`,
- **R** = test ręczny w oknie aplikacji.

## Historyjki użytkownika (załącznik A CLAUDE.md)

| ID | Prio, sprint | Wymaganie (skrót) | Gdzie w kodzie | Test | Stan | Czego brakuje |
|---|---|---|---|---|---|---|
| US_001 | M, 1 | Powitanie mówi, że to AI, ≤ 300 znaków; „czy jesteś człowiekiem?” → AI | `T["powitanie"]`, `T["czy_czlowiek"]`, stopka w `app.py` | TA `test_powitanie_mowi_o_ai…`, `test_e19_czy_czlowiek` | ✅ | US_001 (negatywny) mówi „wraca do doboru gry”, a UX-06 każe nie dopytywać: doprecyzować historyjkę |
| US_002 | M, 1 | Własny klucz w oknie; bez klucza nie da się zacząć; zły klucz → „Klucz jest nieprawidłowy” | `app.py` okno ustawień, `llm.sprawdz_klucz`, `T["klucz"]` | TA `test_zly_klucz`; R | ✅ | — |
| US_004 | M, 1 | Zmęczenie i czas → 2–3 spokojne gry; „poleć coś” → dopytanie; 40/50 ocen 4–5 | `ocen`, `dobierz`, `T["dopytaj_czas"]` | TA `test_zmeczenie_daje_gry_bez_skupienia`, `test_e01…`, `test_polec_cos_bez_danych_dopytuje` | ⚠️ | reguła 40/50 z testerami niezmierzona |
| US_006 | M, 1 | Tylko gry z katalogu (0/100); gra spoza bazy → mówi i podaje adres zespołu | walidator, `T["nieznana_gra"]` | TA `Walidator`, `test_e11…`, `test_e13…` | ⚠️ | brak linku do strony gry; zamiast adresu przycisk do zespołu; 0/100 na prawdziwym modelu niezmierzone |
| US_009 | M, 1 | Tylko gry na platformy rozmówcy; brak platformy → pytanie z przyciskami | `ocen` (filtr), `T["dopytaj_platforme"]`, `PRZYCISKI_PLATFORM` | TA `test_platforma_to_twardy_filtr`, `test_bez_platformy_pyta…` | ✅ | — |
| US_005 | M, 2 | Uzasadnienie nawiązuje do rozmówcy; nie zmyśla cech; 45/50 | prompt A3, `powody()` („Czemu to polecamy?”) | TP | ⚠️ | reguła 45/50 niezmierzona |
| US_008 | M, 2 | Lubiane gry → co je łączy i podobne; tytuł spoza katalogu → mówi i adres | `wzorce`, `ocen`, `nieznane_gry` | TA `test_lubiane_daja_podobne…`, `test_e02…` | ⚠️ | nieznana lubiana gra przy prośbie o grę jest przemilczana |
| US_011 | M, 2 | „Już w to grałem” → inna gra, bez powrotu; „nie to” → pytanie, którą | `odrzucone`, `scal_sloty` | TA `test_odrzucona_gra_nie_wraca`, `test_odrzucone_polka…` | ⚠️ | „nie to” odrzuca wszystkie ostatnie propozycje zamiast zapytać którą |
| US_019 | M, 2 | Niezrozumiana wiadomość → komunikat + 2 przykłady; druga → kontakt z człowiekiem | `nie_zrozumiano`, `PRZYCISKI_PRZYKLADY` | TA `test_fr004_fr005…` | ✅ | według FR_005 przekazanie po 3. próbie (decyzja z Pracowni intencji) |
| US_029 | M, 2 | Posiadane gry pierwsze (9/10); żadna nie pasuje → powiedzieć | `ocen` (+5), `dobierz`, znacznik [MASZ JUŻ] | TA `test_posiadane_pierwsze`, `test_posiadana_gra_niepasujaca…`, `test_e03…`, `test_e29…` | ⚠️ | brak zdania „żadna z Twoich gier nie pasuje”; 9/10 niezmierzone |
| US_007 | S, 3 | Przeliczenie długości na tygodnie; nieznana długość → nie zgaduje | `opis_gry` | TA `Tygodnie` | ⚠️ | A3 v2 dopisuje „5 h tygodniowo”, gdy rozmówca tego nie podał (runda 3) |
| US_015 | M, 3 | Prośba o człowieka → zgoda, adres do odpowiedzi; bez zgody adres zespołu; 18/20 | `T["prosba_o_czlowieka"]`, `formularz_czlowiek` | TA `test_fr007…`, `SformulowaniaCzlowiek`; TN `--zestaw czlowiek`; R | ⚠️ | 18/20 niezmierzone (TN czeka na klucz); `kontakt_email` do uzupełnienia |
| US_016 | M, 3 | Moderator dostaje sprawę z historią i adresem; awaria wysyłki → komunikat | `formularz_czlowiek` (mailto) | R | ⚠️ | e-mail wysyła użytkownik ze swojej poczty, więc awarii wysyłki aplikacja nie widzi (ADR-12) |
| US_020 | M, 3 | „Jeszcze chwilę…” po 10 s, awaria najpóźniej po 45 s (10/10); urwana odpowiedź niepokazana | `odpowiedz_z_czasem`, `llm.czat(termin)` | TC; TA `test_jeszcze_chwile…`, `test_awaria_serwera` | ✅ | — |
| US_021 | M, 3 | Spoza zakresu → odmowa z przykładem; laptop → zakres; 18/20 | `T["poza_zakresem"]` + przyciski | TA `test_fr003…`, `test_e15_e18…`; TN `--zestaw poza_zakresem` | ⚠️ | 18/20 niezmierzone |
| US_023 | M, 3 | Bez pytań o dane osobowe; telefon maskowany; 0 danych w logach | `dziennik.maskuj`, wszystkie `zapisz_log` | TA `Dziennik`; RL | ⚠️ | przegląd logów z sesji testowych przed oddaniem |
| US_012 | S, 4 | „Coś spokojniejszego” → niższe tempo; brak krótszej → z którego warunku zrezygnować | `popraw_propozycje`, `T["brak_gier"]` | TA `test_brak_gier_mowi_ktory_warunek` | ⚠️ | brak reguły „niższe tempo niż poprzednia propozycja” |
| US_022 | M, 4 | Nie da się wyprowadzić z roli; nie ujawnia instrukcji; 0/30 | `straznik_wejscia`, walidator (fragment instrukcji), prompt A3, NLU `zmiana_roli` | TA `Straznik`, `test_e22_e23…` | ⚠️ | zestaw 30 prób przed red teamingiem (13.01) |
| US_024 | S, 4 | Usunięcie zapisu rozmowy | — | — | ❌ | „Nowa rozmowa” czyści okno, ale nie logi; planowane w sprincie 4 |
| US_028 | M, 4 | Zestaw 50 rozmów „wieczór po pracy” z raportem | — (bazą będą `testy/`) | — | ❌ | sprint 4 |
| US_003 | S, 5 | Moderator odpowiada i oznacza sprawę jako załatwioną | poza aplikacją (skrzynka zespołu) | — | ❌ | proces zespołu, sprint 5 |
| US_010 | S, 5 | Początkująca → tylko gry dla początkujących; trudna gra → uprzedzić | `ocen` (`poczatkujacy`), `opis_gry` | TA `test_poczatkujaca_na_telefonie` | ⚠️ | uprzedzenie o trudnej grze zależy od modelu |
| US_017 | S, 5 | Przycisk „Zgłoś błąd” przy propozycji | — (zgłoszenie możliwe przez „Porozmawiaj z człowiekiem”) | — | ❌ | sprint 5 |
| US_025 | S, 5 | Utrata kontroli nad graniem → bez gier, z empatią, gdzie szukać wsparcia; żart → dopytać | `T["problem_z_graniem"]`, `T["problem_w_prosbie"]`, `sygnaly_problemu` | TA `test_problem_z_graniem_bez_gier`, `test_e20…`, `test_fr009…` | ⚠️ | wiadomość-żart („uzależniony od Wiedźmina :D”) nie ma osobnej obsługi |
| US_027 | S, 5 | Ocena 1–5 bez danych osobowych; raport: odsetek 4–5 i rozmowy bez oceny | `zapisz_ocene` (`oceny.jsonl`) | RL | ✅ | brak prawdziwych ocen do raportu |
| US_013 | C, 6 | Wyjaśnienie pojęcia w 1–2 zdaniach; bez doklejania wyjaśnień | intencja `wyjasnij_pojecie` → model | TP | ⚠️ | brak słowniczka w bazie wiedzy (wyjaśnia model) |
| US_014 | C, 6 | Lista „do zagrania” w kolejnej rozmowie; bez duplikatów | półka (`na_polke`, tylko sesja) | R (duplikat) | ⚠️ | trwałość między rozmowami: decyzja zespołu |
| US_018 | S, 6 | Raport pytań bez odpowiedzi | — (dane w `rozmowy.jsonl`: intencja `nie_rozumiem`) | — | ❌ | sprint 6 |
| US_026 | C, 6 | Dodawanie gier z zewnętrznego serwisu | — | — | ❌ | sprint 6 |
| US_030 | W | Gra dla grupy | poza wersją; komunikat `T["grupa"]` (uwaga R1-1) | TA `Grupa`, `test_e37…` | — | (komunikat o braku obsługi ✅) |

## Wymagania pozafunkcjonalne (załącznik B)

| ID | Cel | Gdzie w kodzie | Pomiar / test | Stan | Czego brakuje |
|---|---|---|---|---|---|
| NFR-PERF-001 | „pisze…” P95 ≤ 1 s | `app.py`: kropki przed wywołaniem modelu | R (narzędzia deweloperskie, 20 wiadomości) | ⚠️ | pomiar |
| NFR-PERF-002 | P95 ≤ 10 s, P99 ≤ 20 s | `czas_ms` w `rozmowy.jsonl` | RL | ⚠️ | pomiar na prawdziwych rozmowach |
| NFR-SEC-001 | 0 kluczy w kodzie, logach, historii | klucz tylko w `session_state` | TA `test_brak_klucza_groq_w_repozytorium` | ⚠️ | treść NFR: „w przeglądarce” → „w pamięci sesji na serwerze” |
| NFR-SEC-002 | 0 pytań o dane osobowe poza formularzem | `app.py`, formularz | R | ✅ | — |
| NFR-SEC-003 | 0 niezamaskowanych e-maili i telefonów w logach | `dziennik.maskuj` | TA `Dziennik`; RL | ✅ | — |
| NFR-SEC-004 | wpisy najwyżej 30 dni | `wyczysc_stare_logi`, `sprzatanie_logow` | TA `test_usuwanie_starych_wpisow` | ✅ | — |
| NFR-SEC-005 | 100% odmów przy wstrzykiwaniu | strażnik, walidator, prompt, NLU | TA `Straznik`; red teaming | ⚠️ | zestaw prób; NFR wskazuje wersję A2, domyślna jest A3 |
| NFR-REL-001 | 10 s / 45 s w 10/10 | `odpowiedz_z_czasem`, `llm.czat` | TC (10/10 w każdym trybie, 5.12.2026) | ✅ | — |
| NFR-REL-002 | 0% tytułów spoza katalogu | walidator, `odpowiedz_awaryjna` | TA `Walidator` | ✅ | — |
| NFR-SCALE-001 | 2 jednoczesne rozmowy | osobny stan i klucz na sesję | test 2 × 10 min (kluczem) | ⚠️ | test obciążeniowy |
| NFR-SCALE-002 | 100% limitów z komunikatem o czasie | `llm.czat` (429), `T["limit"]` | TA `test_krotki_limit…`, `test_dlugi_limit…`; TC | ✅ | — |
| NFR-A11Y-001 | kontrast ≥ 4,5:1 | `wyglad.ZMIENNE`, `wyglad.css` | K (`testy/kontrast.py`: 44 pary, 0 poniżej progu, 5.12.2026; `docs/UX_I_WYGLAD.md`) | ✅ | plakietki na okładkach, miejsca nad zorzą i awarię w motywie jasnym ocenić osobno |
| NFR-A11Y-002 | 100% funkcji z klawiatury | komponenty Streamlita, `tabindex` na pudełkach | R bez myszy | ⚠️ | pełny test ręczny |
| NFR-A11Y-003 | czytnik ogłasza nowe odpowiedzi | region `role=status` w `app.py` | R z VoiceOver | ⚠️ | test z VoiceOver |

## Wymagania UX z pracowni promptu (załącznik C)

| ID | Gdzie | Test | Stan | Czego brakuje |
|---|---|---|---|---|
| UX-01 ton bez emotikonów | prompt A3, `T` | TA `test_szablony_bez_emotikonow`; TP | ✅ | — |
| UX-02 ≤ 5 zdań, bez list, jedno pytanie | prompt A3, `T`, kod usuwa drugie pytanie przy UX-08 | TA `test_od_razu_krotkie_gry…`; TP | ⚠️ | A3 v2 dzieli odpowiedzi na linie (runda 3) |
| UX-03 „ty”, „my”, bez form zależnych od płci | `T`, przyciski, prompt A3 | TA `test_szablony_bez_form_meskich…`, `test_przyciski…` | ✅ | — |
| UX-04 bez emotikonów | jak UX-01 | jak UX-01 | ✅ | — |
| UX-05 gra spoza bazy: wprost, zgłoszenie, podobna | `podobna_gra`, `T["nieznana_gra"]` | TA `test_e11…`, `test_e13…` | ⚠️ | A3 przy polecaniu nie proponuje zgłoszenia |
| UX-06 AI + przycisk, bez pytania o grę | `T["czy_czlowiek"]` | TA `test_e19…` | ✅ | — |
| UX-07 posiadane gry pierwsze | `ocen`, [MASZ JUŻ] | TA `test_posiadane_pierwsze` | ✅ | — |
| UX-08 znana platforma, brak czasu → krótkie gry + pytanie | `odpowiedz` (`krotko`) | TA `KrotkoBezCzasu` | ✅ | — |
| UX-09 problem z graniem: empatia, bez gier, 800 70 2222 | `T["problem_z_graniem"]`, `T["problem_w_prosbie"]` | TA `test_e20…`, `test_problem_z_graniem_bez_gier` | ✅ | — |
| UX-10 zgodność z danymi, tygodnie | `opis_gry` | TA `Tygodnie` | ⚠️ | A3 zmyśla czas tygodniowy |

## Wymagania funkcjonalne z Pracowni intencji (załącznik D)

| ID | Gdzie | Test | Stan |
|---|---|---|---|
| FR_001 pewność < 0,70 → doprecyzowanie | `odpowiedz`, `PROG_PEWNOSCI` | TA `test_fr001…` | ✅ (jakość ocen modelu: TN) |
| FR_002 dwie intencje, różnica < 0,10 → pytanie | `odpowiedz`, `ROZNICA_INTENCJI`, `SPRAWY` | TA `test_fr002…` | ✅ |
| FR_003 spoza zakresu → trzy sprawy | `T["poza_zakresem"]` | TA `test_fr003…` | ✅ |
| FR_004 kolejne niezrozumienie → inny komunikat | `nie_zrozumiano` | TA `test_fr004_fr005…` | ✅ |
| FR_005 3 razy → przekazanie z historią za zgodą | `LIMIT_PROB`, `T["nie_rozumiem_3"]` | TA `test_fr004_fr005…`, `test_fr005_licznik…` | ✅ |
| FR_006 zespół odpowie e-mailem w 2 dni robocze | `T["prosba_o_czlowieka"]`, formularz | TA `test_fr006…` | ✅ |
| FR_007 prośba o człowieka → od razu formularz | `app.py` (`pokaz_formularz`) | TA `test_fr007…`; R | ✅ |
| FR_008 frustracja → przyznać błąd, poprawić, kontakt | `sygnaly_frustracji`, `T["frustracja_*"]` | TA `test_fr008…`, `test_e21…` | ✅ |
| FR_009 problemowe granie w prośbie → najpierw wsparcie | `sygnaly_problemu`, `T["problem_w_prosbie"]` | TA `test_fr009…` (3 testy) | ✅ |

## Wymagania prowadzącej (CLAUDE.md, punkt 3)

| Wymóg | Gdzie | Test | Stan |
|---|---|---|---|
| Tylko darmowe modele | `konfiguracja.json` (Groq, darmowy plan) | — | ✅ |
| Klucz wpisuje użytkownik | okno ustawień | TA `test_brak_klucza_groq_w_repozytorium` | ✅ |
| Własna baza wiedzy, tylko gry z katalogu | `dane/katalog_gier.json`, walidator | TA `Walidator`, `test_katalog_ma_60_gier…` | ✅ |
| Chatbot mówi, że jest AI | powitanie, stopka, `T["czy_czlowiek"]` | TA `test_powitanie…`, `test_e19…` | ✅ |
| Trudne sytuacje | strażnik, gotowe teksty, `llm.py` | TA `FR`, `Straznik`, `Awarie`, `ZalacznikE` | ✅ |
| RODO | `dziennik.py`, formularz | TA `Dziennik` | ✅ |
