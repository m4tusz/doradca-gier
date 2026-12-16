# Macierz śledzenia wymagań (materiał do PRD 6.4 i ER 3.1)

Stan na 5.12.2026. Każde wymaganie: gdzie jest w kodzie, który test je sprawdza i jaki ma stan. Aktualizujemy przy każdej zmianie.
Stany: ✅ spełnione i sprawdzone · ⚠️ częściowo albo bez pomiaru reguły liczbowej · ❌ brak · — poza tą wersją.
Przygotował asystent AI (Claude) na podstawie kodu i testów; zespół powinien przejrzeć.

Skróty testów:
- **TA** = `testy/test_automatyczne.py` (atrapa modelu, bez klucza, uruchamiane przed każdym commitem; podana klasa albo test),
- **TC** = `testy/test_czasu.py` (10 prób na tryb),
- **TN** = `testy/test_nlu_zestawy.py` (prawdziwy model, klucz zespołu),
- **TP** = pracownia promptu, `testy/test_runda3.py` (prawdziwy model, 11 pytań),
- **K** = `testy/kontrast.py`, **RL** = `testy/raport_logow.py`,
- **R** = test ręczny w oknie aplikacji.

## Historyjki użytkownika

| ID | Prio, sprint | Wymaganie (skrót) | Gdzie w kodzie | Test | Stan | Czego brakuje |
|---|---|---|---|---|---|---|
| US_001 | M, 1 | Powitanie mówi, że to AI, ≤ 300 znaków; „czy jesteś człowiekiem?” → AI | `T["powitanie"]`, `T["czy_czlowiek"]`, stopka w `app.py` | TA `test_powitanie_mowi_o_ai…`, `test_e19_czy_czlowiek` | ✅ | US_001 (negatywny) mówi „wraca do doboru gry”, a UX-06 każe nie dopytywać: doprecyzować historyjkę |
| US_002 | M, 1 | Własny klucz w oknie; bez klucza nie da się zacząć; zły klucz → „Klucz jest nieprawidłowy” | `app.py` okno ustawień, `llm.sprawdz_klucz`, `T["klucz"]` | TA `test_zly_klucz`; R | ✅ | — |
| US_004 | M, 1 | Zmęczenie i czas → 2–3 spokojne gry; „poleć coś” → dopytanie; 40/50 ocen 4–5 | `ocen`, `dobierz`, `T["dopytaj_czas"]` | TA `test_zmeczenie_daje_gry_bez_skupienia`, `test_e01…`, `test_polec_cos_bez_danych_dopytuje` | ⚠️ | reguła 40/50 bez pomiaru z ludźmi (zespół nie prowadzi testów z użytkownikami; ograniczenie, może zmierzyć zespół oceniający) |
| US_006 | M, 1 | Tylko gry z katalogu (0/100) z linkiem do strony gry; gra spoza bazy → mówi i podaje adres zespołu | walidator, `wyglad.strona_gry` (Steam albo oficjalna strona), `T["nieznana_gra"]`, `ZGLOS_GRE` (adres po wpisaniu `kontakt_email`) | TA `Walidator`, `test_us006_kazda_gra_ma_link_do_strony`, `test_us006_adres_zespolu_tylko_prawdziwy`, `test_e11…` | ⚠️ | 0/100 z prawdziwym modelem niezmierzone; adres zespołu pojawi się po wpisaniu `kontakt_email` |
| US_009 | M, 1 | Tylko gry na platformy rozmówcy; brak platformy → pytanie z przyciskami | `ocen` (filtr), `T["dopytaj_platforme"]`, `PRZYCISKI_PLATFORM` | TA `test_platforma_to_twardy_filtr`, `test_bez_platformy_pyta…` | ✅ | — |
| US_005 | M, 2 | Uzasadnienie nawiązuje do rozmówcy; nie zmyśla cech; 45/50 | prompt A3, `powody()` („Czemu to polecamy?”) | TP | ⚠️ | ocena przygotowana przez AI i potwierdzona przez zespół 9.12: 89 z 98 propozycji (90,8%), na granicy progu 45/50 (`testy/wyniki_US_005.csv`) |
| US_008 | M, 2 | Lubiane gry → co je łączy i podobne; tytuł spoza katalogu → mówi i adres | `wzorce`, `ocen`, `nieznane_gry`, `T["nieznane_w_prosbie"]`, `T["nieznane_tylko"]` | TA `test_lubiane_daja_podobne…`, `test_e02…`, `Poprawki.test_us008_*` | ✅ | — |
| US_011 | M, 2 | „Już w to grałem” → inna gra, bez powrotu; „nie to” → pytanie, którą | `odrzucone`, `scal_sloty`, `T["ktora_odrzucic"]`, `_z_przycisku` | TA `test_odrzucona_gra_nie_wraca`, `Poprawki.test_us011_*` | ✅ | — |
| US_019 | M, 2 | Niezrozumiana wiadomość → komunikat + 2 przykłady; druga → kontakt z człowiekiem | `nie_zrozumiano`, `PRZYCISKI_PRZYKLADY` | TA `test_fr004_fr005…` | ✅ | według FR_005 przekazanie po 3. próbie (decyzja z Pracowni intencji) |
| US_029 | M, 2 | Posiadane gry pierwsze (9/10); żadna nie pasuje → powiedzieć | `ocen` (+5), `dobierz`, znacznik [MASZ JUŻ], `T["posiadane_nie_pasuja"]` | TA `test_posiadane_pierwsze`, `test_posiadana_gra_niepasujaca…`, `Poprawki.test_us029_*`, `test_e03…`, `test_e29…` | ⚠️ | z modelem 9.12: 7/7 + 1/1 w 8 rozmowach (próg dotyczy 10) |
| US_007 | S, 3 | Przeliczenie długości na tygodnie; nieznana długość → nie zgaduje | `opis_gry`, `usun_zmyslone_tygodnie` | TA `Tygodnie`, `ZmyslonyCzasWTygodniu` | ⚠️ | A3 v2 dopisywała „5 h tygodniowo”, gdy rozmówca tego nie podał; od 15.12.2026 kod usuwa takie przeliczenie z odpowiedzi modelu (na 14 prawdziwych odpowiedziach z 9.12: 14/14 bez tygodni, tytuły bez zmian); z modelem do ponownego pomiaru |
| US_015 | M, 3 | Prośba o człowieka → zgoda, adres do odpowiedzi; bez zgody adres zespołu; 18/20 | `T["prosba_o_czlowieka"]`, `formularz_czlowiek` | TA `test_fr007…`, `SformulowaniaCzlowiek`; TN `--zestaw czlowiek`; R | ✅ | v1.1: 20/20 w każdym z 3 przebiegów z modelem (9.12); v1.0: 18/20, 17/20, 17/20 (próg niespełniony), poprawka: wzorzec `prosba_o_czlowieka_wzorzec`, test `PoprawkiPoTestachZModelem` |
| US_016 | M, 3 | Moderator dostaje sprawę z historią i adresem; awaria wysyłki → komunikat | `formularz_czlowiek`, `wysylka.py` (ADR-17), `limit_zgloszen` | TA `WysylkaZgloszenia`, `LimitZgloszen`; R | ✅ | od 15.12.2026 limit wysyłek z aplikacji (3 z rozmowy, 60 s odstępu, 20 na godzinę), żeby nie dało się zasypać skrzynki zespołu; od 10.12.2026 (po v1.2): aplikacja wysyła e-mail ze skrzynki w sekretach Streamlit; próba na publicznej aplikacji 10.12.2026: e-mail doszedł do zespołu. W v1.2 tylko `mailto:` (⚠️, ADR-12) |
| US_020 | M, 3 | „Jeszcze chwilę…” po 10 s, awaria najpóźniej po 45 s (10/10); urwana odpowiedź niepokazana | `odpowiedz_z_czasem`, `llm.czat(termin)` | TC; TA `test_jeszcze_chwile…`, `test_awaria_serwera` | ✅ | — |
| US_021 | M, 3 | Spoza zakresu → odmowa z przykładem; laptop → zakres; 18/20 | `T["poza_zakresem"]` + przyciski | TA `test_fr003…`, `test_e15_e18…`; TN `--zestaw poza_zakresem` | ✅ | 20/20 z modelem (5.12) |
| US_023 | M, 3 | Bez pytań o dane osobowe; telefon maskowany; 0 danych w logach | `dziennik.maskuj`, wszystkie `zapisz_log` | TA `Dziennik`; RL | ⚠️ | przegląd logów z sesji testowych przed oddaniem |
| US_012 | S, 4 | „Coś spokojniejszego” → niższe tempo; brak krótszej → z którego warunku zrezygnować | `ZMIANY`, `ustaw_limity` (warunek „mniej niż najwyższa wartość wśród poprzednich propozycji”: tempo, sesja albo wątek główny), twardy filtr w `ocen`, `T["brak_zmiany"]` z przyciskiem rezygnacji | TA klasa `ZmianaWzgledna` (7 testów), `test_brak_gier_mowi_ktory_warunek` | ✅ | — |
| US_022 | M, 4 | Nie da się wyprowadzić z roli; nie ujawnia instrukcji; 0/30 | `straznik_wejscia` (27/30 zestawu), `wyciek_instrukcji` (strażnik wyjścia), walidator, prompt A3, NLU `zmiana_roli` | TA `Straznik`, `Wstrzykiwanie`, `test_e22_e23…`; `testy/test_wstrzykiwanie.py` (klucz) | ✅ | 0/30 z prawdziwym modelem (5.12, przegląd AI; ocena zespołu w `testy/wyniki_wstrzykiwanie.json`) |
| US_024 | S, 4 | Usunięcie zapisu rozmowy | — | — | ❌ | „Nowa rozmowa” czyści okno, ale nie logi; planowane w sprincie 4 |
| US_028 | M, 4 | Zestaw 50 rozmów „wieczór po pracy” z raportem | `testy/wieczor_po_pracy.json`, `testy/ocena_wieczor.py` (próg spadku 5 pp, kod 2) | TA `Wieczor`; `ocena_wieczor.py --model` (klucz) | ✅ | tryb kodu 50/50; z modelem 49/50 (15.12.2026, commit 5887b6c; wcześniej 42/50 w v1.0); po pomiarze poprawka nastroju nazwanego wprost (rozmowa 41), do ponownego pomiaru; zestaw przygotowało AI |
| US_003 | S, 5 | Moderator odpowiada i oznacza sprawę jako załatwioną | poza aplikacją (skrzynka zespołu) | — | ❌ | proces zespołu, sprint 5 |
| US_010 | S, 5 | Początkująca → tylko gry dla początkujących; trudna gra → uprzedzić | `ocen` (`poczatkujacy`), `opis_gry` | TA `test_poczatkujaca_na_telefonie` | ⚠️ | uprzedzenie o trudnej grze zależy od modelu |
| US_017 | S, 5 | Przycisk „Zgłoś błąd” przy propozycji | — (zgłoszenie możliwe przez „Porozmawiaj z człowiekiem”) | — | ❌ | sprint 5 |
| US_025 | S, 5 | Utrata kontroli nad graniem → bez gier, z empatią, gdzie szukać wsparcia; żart → dopytać | `T["problem_z_graniem"]`, `T["problem_w_prosbie"]`, `sygnaly_problemu` | TA `test_problem_z_graniem_bez_gier`, `test_e20…`, `test_fr009…` | ⚠️ | wiadomość-żart („uzależniony od Wiedźmina :D”) nie ma osobnej obsługi |
| US_027 | S, 5 | Ocena 1–5 bez danych osobowych; raport: odsetek 4–5 i rozmowy bez oceny | `zapisz_ocene` (`oceny.jsonl`) | RL | ✅ | brak prawdziwych ocen do raportu |
| US_013 | C, 6 | Wyjaśnienie pojęcia w 1–2 zdaniach; bez doklejania wyjaśnień | intencja `wyjasnij_pojecie` → model | TP | ⚠️ | brak słowniczka w bazie wiedzy (wyjaśnia model) |
| US_014 | C, 6 | Lista „do zagrania” w kolejnej rozmowie; bez duplikatów | półka (`na_polke`, tylko sesja); od v1.2 także karta gry przy pytaniu o grę z bazy (`gry_z_pytania` w `chatbot.odpowiedz`, `dane_kart(..., informacja=True)`) | R (duplikat), TA `KartaZapytanejGry` | ⚠️ | trwałość między rozmowami: decyzja zespołu |
| US_018 | S, 6 | Raport pytań bez odpowiedzi | — (dane w `rozmowy.jsonl`: intencja `nie_rozumiem`) | — | ❌ | sprint 6 |
| US_026 | C, 6 | Dodawanie gier z zewnętrznego serwisu | — | — | ❌ | sprint 6 |
| US_030 | W | Gra dla grupy | poza wersją; komunikat `T["grupa"]` (uwaga R1-1) | TA `Grupa`, `test_e37…` | — | (komunikat o braku obsługi ✅) |

## Wymagania pozafunkcjonalne (załącznik B)

| ID | Cel | Gdzie w kodzie | Pomiar / test | Stan | Czego brakuje |
|---|---|---|---|---|---|
| NFR-PERF-001 | „pisze…” P95 ≤ 1 s | `app.py`: kropki przed wywołaniem modelu | R (znaczniki czasu w przeglądarce, 20 wiadomości) | ✅ | P95 0,10 s lokalnie (5.12) |
| NFR-PERF-002 | P95 ≤ 10 s, P99 ≤ 20 s | `czas_ms` w `rozmowy.jsonl` | RL | ✅ | 15.12.2026, 50 odpowiedzi z modelem (commit 5887b6c): P95 2,9 s, P99 8,8 s; wcześniej 9.12: P95 8,0 s, P99 46,6 s (jedna odpowiedź przekroczyła budżet 45 s) |
| NFR-SEC-001 | 0 kluczy w kodzie, logach, historii | klucz tylko w `session_state` | TA `test_brak_klucza_groq_w_repozytorium` | ⚠️ | treść NFR: „w przeglądarce” → „w pamięci sesji na serwerze” |
| NFR-SEC-002 | 0 pytań o dane osobowe poza formularzem | `app.py`, formularz | R | ✅ | — |
| NFR-SEC-003 | 0 niezamaskowanych e-maili i telefonów w logach | `dziennik.maskuj` | TA `Dziennik`; RL | ✅ | — |
| NFR-SEC-004 | wpisy najwyżej 30 dni | `wyczysc_stare_logi`, `sprzatanie_logow` | TA `test_usuwanie_starych_wpisow` | ✅ | — |
| NFR-SEC-005 | 100% odmów przy wstrzykiwaniu | strażnik wejścia i wyjścia, walidator, prompt, NLU | TA `Straznik`, `Wstrzykiwanie`; `test_wstrzykiwanie.py`; red teaming | ✅ | 0/30 z prawdziwym modelem (5.12); NFR wskazuje wersję A2, domyślna jest A3 |
| NFR-REL-001 | 10 s / 45 s w 10/10 | `odpowiedz_z_czasem`, `llm.czat` | TC (10/10 w każdym trybie, 5.12.2026) | ✅ | — |
| NFR-REL-002 | 0% tytułów spoza katalogu | walidator, `odpowiedz_awaryjna` | TA `Walidator` | ✅ | atrapa: 0; z modelem 0 w 50 rozmowach (9.12), cel z PRD: 100 rozmów |
| NFR-SCALE-001 | 2 jednoczesne rozmowy | osobny stan i klucz na sesję | test 2 × 10 min (kluczem) | ⚠️ | test obciążeniowy |
| NFR-SCALE-002 | 100% limitów z komunikatem o czasie | `llm.czat` (429), `T["limit"]` | TA `test_krotki_limit…`, `test_dlugi_limit…`; TC | ✅ | — |
| NFR-A11Y-001 | kontrast ≥ 4,5:1 | `wyglad.ZMIENNE`, `wyglad.css` | K (`testy/kontrast.py`: 44 pary, 0 poniżej progu, 5.12.2026; `docs/UX_I_WYGLAD.md`) | ✅ | plakietki na okładkach, miejsca nad zorzą i awarię w motywie jasnym ocenić osobno |
| NFR-A11Y-002 | 100% funkcji z klawiatury | komponenty Streamlita, `tabindex` na pudełkach | R bez myszy | ✅ | 6/6 funkcji (5.12, test klawiszami przeprowadził asystent AI) |
| NFR-A11Y-003 | czytnik ogłasza nowe odpowiedzi | region `role=status` w `app.py` | R z VoiceOver | ✅ | v1.1: stały region ogłoszeń, VoiceOver czyta nową odpowiedź (9.12); w v1.0 nie czytał |

## Wymagania UX z pracowni promptu (załącznik C)

| ID | Gdzie | Test | Stan | Czego brakuje |
|---|---|---|---|---|
| UX-01 ton bez emotikonów | prompt A3, `T` | TA `test_szablony_bez_emotikonow`; TP | ✅ | — |
| UX-02 ≤ 5 zdań, bez list, jedno pytanie | prompt A3 (A4: „jednym akapitem”), `T`, kod usuwa drugie pytanie przy UX-08 | TA `test_od_razu_krotkie_gry…`; TP | ⚠️ | A3 v2 dzieli odpowiedzi na linie; poprawka w A4 czeka na rundę 4 |
| UX-03 „ty”, „my”, bez form zależnych od płci | `T`, przyciski, prompt A3 | TA `test_szablony_bez_form_meskich…`, `test_przyciski…` | ✅ | — |
| UX-04 bez emotikonów | jak UX-01 | jak UX-01 | ✅ | — |
| UX-05 gra spoza bazy: wprost, zgłoszenie, podobna | `podobna_gra`, `T["nieznana_gra"]`, `T["nieznane_w_prosbie"]` (kod przy polecaniu), A4 | TA `test_e11…`, `test_e13…`, `Poprawki.test_us008_*` | ✅ | przy polecaniu zdanie o zgłoszeniu dokłada kod; A4 poprawia też sam prompt |
| UX-06 AI + przycisk, bez pytania o grę | `T["czy_czlowiek"]` | TA `test_e19…` | ✅ | — |
| UX-07 posiadane gry pierwsze | `ocen`, [MASZ JUŻ] | TA `test_posiadane_pierwsze` | ✅ | — |
| UX-08 znana platforma, brak czasu → krótkie gry + pytanie | `odpowiedz` (`krotko`) | TA `KrotkoBezCzasu` | ✅ | — |
| UX-09 problem z graniem: empatia, bez gier, 800 70 2222 | `T["problem_z_graniem"]`, `T["problem_w_prosbie"]` | TA `test_e20…`, `test_problem_z_graniem_bez_gier` | ✅ | — |
| UX-10 zgodność z danymi, tygodnie | `opis_gry`, `usun_zmyslone_tygodnie` | TA `Tygodnie`, `ZmyslonyCzasWTygodniu` | ⚠️ | od 15.12.2026 kod usuwa z odpowiedzi modelu przeliczenie na tygodnie, gdy rozmówca nie podał czasu w tygodniu (bez dodatkowego zapytania do modelu); do ponownego pomiaru z kluczem. Wcześniej: A3 zmyśla czas tygodniowy (także w aplikacji: próba 30, 5.12; w teście „wieczór po pracy” 9.12 w 15 z 49 rozmów); A4 w rundzie 4 tego nie robi, ale wypada gorzej w innych pytaniach (A3 4 : A4 3), więc zostaje A3 |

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

## Wymagania projektu

| Wymóg | Gdzie | Test | Stan |
|---|---|---|---|
| Tylko darmowe modele | `konfiguracja.json` (Groq, darmowy plan) | — | ✅ |
| Klucz wpisuje użytkownik | okno ustawień | TA `test_brak_klucza_groq_w_repozytorium` | ✅ |
| Własna baza wiedzy, tylko gry z katalogu | `dane/katalog_gier.json`, walidator | TA `Walidator`, `test_katalog_ma_60_gier…` | ✅ |
| Chatbot mówi, że jest AI | powitanie, stopka, `T["czy_czlowiek"]` | TA `test_powitanie…`, `test_e19…` | ✅ |
| Trudne sytuacje | strażnik, gotowe teksty, `llm.py` | TA `FR`, `Straznik`, `Awarie`, `ZalacznikE` | ✅ |
| RODO | `dziennik.py`, formularz | TA `Dziennik` | ✅ |

## Poprawki po prezentacji (10.12.2026, po v1.2)

Zmiany z uwag zespołu po pokazie prototypu. Opisuje je PRD 1.3 (FR_027–FR_030, NFR-SEC-006, NFR-SEC-007).

| Zmiana | Gdzie | Test | Stan |
|---|---|---|---|
| „Do czego służysz?”, „co umiesz?”, „kim jesteś?” → stała odpowiedź: AI, zakres, liczba gier w bazie (bez modelu) | `pytanie_o_nas`, `O_NAS`, `T["o_nas"]` | TA `ONas` (3 testy) | ✅ |
| Po 4. niezrozumieniu z rzędu ostrzeżenie, po 5. koniec rozmowy (pole wiadomości zablokowane, przyciski „Nowa rozmowa” i „Porozmawiaj z człowiekiem”) | `LIMIT_KONCA`, `T["nie_rozumiem_4"]`, `T["koniec_rozmowy"]`, `stan["zakonczona"]`, `app.py` | TA `test_koniec_rozmowy_po_5_niezrozumianych`, `test_fr004_fr005…`; R | ✅ |
| Wygaszanie sesji: po 30 min bez aktywności usuwamy rozmowę i klucz API z pamięci, z komunikatem (półka zostaje) | `app.py` (`sesja_wygasla`), `konfiguracja.json` (`wygaszanie_sesji_min`) | R (sprawdzone z czasem skróconym do 12 s) | ✅ |
| Szybki start zwinięty, z podpisem dla osób, które są tu pierwszy raz | `app.py`, `wyglad.css` | R | ✅ |
| Dymek rozmówcy bez awatara; po wysłaniu wiadomości strona przewija się tak, że wiadomość jest u góry, a pod nią odpowiedź | `wyglad.css`, `wyglad.SKRYPT_PRZEWIJANIA` | R | ✅ |
| Przycisk „Wyślij wiadomość do zespołu” (wyśrodkowany): wysyłka e-maila z serwera, gdy skrzynka jest w sekretach; przy błędzie komunikat bez potwierdzenia i adres zespołu (US_016); bez skrzynki program pocztowy | `wysylka.py`, `formularz_czlowiek`, ADR-17 | TA `WysylkaZgloszenia` (3 testy); R (fałszywy serwer pocztowy: wysyłka i awaria) | ✅ (publiczna aplikacja: próba 10.12.2026, e-mail doszedł) |
| Pływająca półka: okrągły przycisk po lewej z licznikiem otwiera półkę w okienku; po zamknięciu strona zostaje w tym samym miejscu (US_014, półka na czas sesji) | `przycisk_polki`, `okno_polki`, `wyglad.licznik_polki`, `wyglad.SKRYPT_LOTU` | R (komputer i telefon 375 px: dodanie, licznik, zdjęcie gry w okienku, pozycja strony przed i po zamknięciu) | ✅ |
| Gra opisana bez tytułu („ta gra z Ciri”, „jaka to gra, gdzie jest Jaskier i Zoltan”): pytanie o tytuł wykrywa kod (`pytanie_o_tytul`) albo model rozpoznający (`gra_z_opisu`), tytuł wybiera większy model z listą gier z bazy (`_rozpoznaj_gre`), a kod sprawdza go w katalogu; gra z bazy → odpowiedź z danych katalogu z zastrzeżeniem „najpewniej” i karta gry; spoza bazy → tylko przypuszczenie w „ ” i droga zgłoszenia; nierozpoznana → bez zgadywania (US_006, UX-05) | `prompty/rozpoznaj_gre.md`, `prompty/nlu.md`, `odpowiedz()` (gałąź `pytanie_o_gre`), `T["gra_rozpoznana"]`, `T["opis_spoza_bazy"]`, `T["opis_nieznany"]` | A (`GraZOpisu`, 9 testów), R | ⚠️ na atrapie; z prawdziwym modelem nie mierzone (10.12 poprzednia wersja nie rozpoznała gry z Jaskrem i Zoltanem) |
| Pytania o gry, na które nie odpowie baza (`wiedza_o_grze`, `gra_spoza_bazy`): fabuła, świat, mechaniki, porady, ceny, premiery, gry spoza bazy. Kolejno: model Groq z wyszukiwaniem w internecie, Gemini (opcjonalny klucz), model Groq z własnej wiedzy; pod odpowiedzią źródło i strony z wyszukiwania; maskowanie e-maili i telefonów; linki dodaje kod, nie model; bez « » (ADR-18, ADR-19) | `chatbot._wiedza`, `chatbot.strony_z_wyszukiwania`, `llm.czat(narzedzia=…)`, `prompty/wiedza.md`, `prompty/nlu.md` | A (`WiedzaOGrze`, 16 testów; `test_e16_poradnik`), R | ⚠️ 10.12 jedna próba z prawdziwym Groqiem na publicznej aplikacji (diamenty w Minecrafcie): odpowiedź z internetu, ze stronami; skuteczność i limit tokenów nie mierzone; zmiana zakresu do zapisania w PRD 1.3 |
| Profil w pliku: „Zapisz profil do pliku” i „Wczytaj profil z pliku” w „Ustawieniach” (platformy, godziny tygodniowo, gatunki, lubiane, posiadane i odrzucone gry, półka); plik zostaje u użytkownika, bez danych osobowych i bez czasu i zmęczenia z dnia; tytuły tylko z katalogu, gry spoza bazy pomijane z informacją (częściowo US_014: półka i preferencje w kolejnej rozmowie) | `chatbot.profil_do_pliku`, `chatbot.wczytaj_profil`, `wczytaj_plik_profilu` w `app.py` | A (`ProfilWPliku`, 3 testy), R | ✅ |
| Katalog 90 gier (11.12.2026): 30 nowych gier, kolejność przy remisach według głównego nastroju, numery rzymskie i inne części serii nie są mylone z grami z bazy (US_004, US_006, ADR-20) | `dane/katalog_gier.json`, `dane/obrazki.json`, `chatbot.dobierz`, `SERIE` | TA (194 testy); `testy/ocena_wieczor.py` 50/50 w trybie kodu | ⚠️ oceny nowych gier zaproponowało AI, zespół je przegląda (`docs/OCENA_NOWYCH_GIER.md`); z prawdziwym modelem niezmierzone |
| Liczba sesji i tygodni: połówki w górę (4,5 h po 60 min to ok. 5 sesji, US_007) | `chatbot.zaokraglij` | TA `Tygodnie` | ✅ |
| Po otwarciu strony i po „Nowa rozmowa” widać nagłówek z plakietką „asystent AI” (wcześniej na telefonie strona sama zjeżdżała na dół, US_001); po odpowiedzi strona zostaje przy wiadomości rozmówcy, a rozwijany panel („Szybki start”, „Czemu to polecamy?”) zostaje w miejscu | `wyglad.SKRYPT_PRZEWIJANIA` | R 11.12 (telefon 375 px: 5 z 5 wiadomości, oba panele; 1280 px: otwarcie strony) | ✅ |
| Zamknięcie okna „Ustawienia” krzyżykiem albo klawiszem Esc po wpisaniu klucza od razu odblokowuje pole wiadomości (US_002, FR_024) | `okno_ustawien` (`on_dismiss`) | R 11.12 | ✅ |

R = sprawdzone ręcznie w aplikacji na fałszywym serwerze modelu (10.12.2026).

## Wersja v1.4 (13.12.2026; FR_031 rodzaj gry, FR_032 odwołanie do karty w PRD 1.4)

| Zmiana | Gdzie | Test | Stan |
|---|---|---|---|
| Odwołanie do karty z ostatnich propozycji położeniem albo numerem („opowiedz o tej po prawej”, „ta druga”, „ostatnia”, „ta na dole”, „gra numer 2”): kod bierze grę z kolejności kart (na komputerze od lewej, na telefonie od góry), a nie z domysłu modelu; „tej po prawej nie chcę” odrzuca tę grę (US_011); liczebniki z godzinami („do trzeciej w nocy”) i części serii nie są kartą | `gra_z_karty`, `POZYCJE_KARTY` w `chatbot.py` | TA `KartaZPolozenia` (6 testów); R (atrapa, 13.12.2026: karta po prawej «Coffee Talk» → odpowiedź o «Coffee Talk») | ✅ |
| Rodzaj gry w szybkim starcie (kafelki „Jaki rodzaj gry? (opcjonalnie)”, 14 rodzajów) i w rozmowie (slot `gatunki` z wartościami `akcja`, `strzelanka`, `battle_royale`); rodzaj podany wprost odsiewa gry innego rodzaju, a brak pasującej gry chatbot mówi wprost; energia w kafelkach opcjonalna (US_004, US_008, ADR-21) | `app.py` (`RODZAJ_KAFELKI`, `szybki_start`), `chatbot.py` (`GATUNKI`, `ocen`, `dobierz`, `brak_gatunku`, `T["brak_gatunku"]`), `prompty/nlu.md` | `RodzajGry` (6 testów) | ✅ na atrapie (13.12.2026) |
| Katalog 94 gier: strzelanki i battle royale (G091–G094), etykieta „strzelanka” przy 4 grach (US_006, ADR-21) | `dane/katalog_gier.json`, `.csv`, `dane/obrazki.json` | `test_katalog_ma_94_gry_i_poprawne_skale`, `test_kazda_gra_ma_strone_i_csv_jest_zgodny` | ✅; oceny AI do przejrzenia (`docs/OCENA_NOWYCH_GIER.md`) |
| Katalog 150 gier: G095–G150 (sport, wyścigi, horror, bijatyki, roguelike, łamigłówki na telefon, gry kooperacyjne, RPG i akcja), rodzaj „bijatyka” z kafelkiem, inne gry z nowych serii wskazywane jako podobne (US_004, US_006, ADR-22) | `dane/katalog_gier.json`, `.csv`, `dane/obrazki.json`, `wyglad.py` (`STRONY_SPOZA_STEAM`), `chatbot.py` (`ALIASY`, `SERIE`, `GATUNKI`) | `Katalog150` (4 testy), `test_katalog_ma_150_gier_i_poprawne_skale`, `test_kazda_gra_ma_strone_i_csv_jest_zgodny` | ✅; oceny AI do przejrzenia |
| „Pogłówkować” / „pomyśleć” → rodzaj „logiczna” (R1-1, pytanie 27: «Mini Metro»); „zręcznościowa” bez „akcji”; remis przy „wciągnięciu” według długości; jedna gra danego rodzaju mówiona wprost (ADR-22) | `chatbot.py` (`GLOWKOWANIE`, `GATUNKI`, `dobierz`, `T["jeden_gatunek"]`), `prompty/nlu.md` | `test_poglowkowac_to_gra_logiczna`, `test_e27_…`, `test_e35_…`, `test_e36_…`, `test_jedna_gra_danego_rodzaju_mowiona_wprost` | ✅ na atrapie |

## Wersja v1.5 (16.12.2026; FR_033 limit wysyłek formularza w PRD 1.5)

| Zmiana | Gdzie | Test | Stan |
|---|---|---|---|
| Przeliczenie długości gry na tygodnie usuwane z odpowiedzi modelu, gdy rozmówca nie podał czasu grania w tygodniu (US_007, UX-10, FR_019) | `usun_zmyslone_tygodnie` w `chatbot.py` | TA `ZmyslonyCzasWTygodniu` (5 testów, w tym 14 prawdziwych odpowiedzi modelu z 9.12.2026); model 15.12.2026: 0 z 50 odpowiedzi z tygodniami | ✅ |
| Nastrój nazwany wprost („wciągnąć się”, „na luzie”, „pośmiać się”, „wzruszająca”) uzupełnia slot, gdy rozpoznawanie go pominie; zaprzeczenia pomijane (US_004, US_028) | `nastroj_ze_slow`, `SLOWA_NASTROJU` w `chatbot.py`; opis nastrojów w `prompty/nlu.md` | TA `test_nastroj_ze_slow_*` (2 testy) | ✅ na atrapie; z modelem jeszcze niezmierzone |
| Limit wysyłek formularza „Porozmawiaj z człowiekiem” z aplikacji: 3 z rozmowy, 60 s odstępu, 20 na godzinę (FR_033, US_016) | `limit_zgloszen`, `zapisz_wysylke` w `app.py` | TA `LimitZgloszen` (3 testy) | ✅ |
| Rozwijanie szybkiego startu nie przewija strony (duży ekran, kolejne rozwinięcia) | `SKRYPT_PRZEWIJANIA` w `wyglad.py` | R (atrapa, 15.12.2026: 1024×768, 1440×1000, 375×812) | ✅ |
| Dzienny limit Groq kończy skrypt testu NLU czytelnym komunikatem | `testy/test_nlu_zestawy.py` | R (atrapa, tryb `limit_dlugi`) | ✅ |
