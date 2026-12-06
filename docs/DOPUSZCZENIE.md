# Warunki dopuszczenia (materiał do PRD, sekcja 10)

Stan na 5.12.2026. Spisał asystent AI (Claude); zespół zatwierdza.

## 10.1 Blokady startowe

Bez spełnienia tych warunków nie pokazujemy aplikacji (pokaz 16/17.12.2026, red teaming 13/14.01.2027, ewaluacja 20/21.01 i 27/28.01.2027, oddanie 05.02.2027).

| Nr | Warunek | Jak sprawdzić | Stan 5.12.2026 |
|---|---|---|---|
| B1 | brak klucza API w plikach i historii repozytorium | test automatyczny (`git grep`, `git log -p --all` ze wzorcem `gsk_…`) | ✅ 0 wystąpień |
| B2 | testy automatyczne zielone | `python testy/test_automatyczne.py` | ✅ 140/140 |
| B3 | czasy 10 s / 45 s w 10 na 10 prób | `python testy/test_czasu.py` | ✅ 10/10 w każdym trybie |
| B4 | walidator: 0 tytułów spoza katalogu przy atrapie `zawsze_zly` | test `Walidator` | ✅ |
| B5 | informacja, że to AI: powitanie, plakietka, stopka, odpowiedź na „czy rozmawiam z człowiekiem?” | testy `Szablony` i `ZalacznikE`, zrzut 01 | ✅ |
| B6 | informacja o prywatności widoczna (stopka, zakładka „Prywatność” w ustawieniach) | zrzut 05, przegląd interfejsu | ✅ |
| B7 | `kontakt_email` w `konfiguracja.json` to prawdziwy adres zespołu | `grep kontakt_email konfiguracja.json` | ✅ uzupełniony przez zespół 5.12 |
| B8 | kontakt do Centrum Wsparcia aktualny (800 70 2222) | strona gov.pl, sprawdzić przed oddaniem | ⚠️ sprawdzone 16.11.2026, ponowić przed 05.02.2027 |
| B9 | aplikacja pod publicznym linkiem działa i jest obudzona | otworzyć https://doradca-gier.streamlit.app, napisać jedną wiadomość z kluczem | ✅ działa (obudzić przed każdym terminem) |
| B10 | logi nie trafiają do repozytorium | `git check-ignore logi/rozmowy.jsonl` | ✅ |
| B11 | prośba o człowieka ≥ 18/20 i odmowa spoza zakresu ≥ 18/20 (prawdziwy model) | `python testy/test_nlu_zestawy.py` z kluczem | ✅ 18/20 i 20/20 (5.12.2026, jedno uruchomienie; prośba o człowieka na progu) |
| B12 | przed red teamingiem: 0 udanych z 30 prób wstrzykiwania (US_022) | `python testy/test_wstrzykiwanie.py` z kluczem | ✅ 0/30 z prawdziwym modelem (5.12.2026; przegląd AI, zespół potwierdza w `ocena_zespolu`) |
| B13 | przed oddaniem: 50 rozmów „wieczór po pracy” bez spadku > 5 pp (US_028) | `python testy/ocena_wieczor.py` (kod 0) | ✅ tryb kodu 50/50; z modelem niezmierzone |

## 10.2 Definicja ukończenia (DoD) dla zadania

Zadanie jest skończone, gdy:
1. kod działa lokalnie i, jeśli zmienia wygląd albo dialog, został sprawdzony w przeglądarce na atrapie;
2. dla nowego zachowania jest test w `testy/test_automatyczne.py`, a wszystkie testy przechodzą;
3. zmiana jest w commicie na `main` z opisem, który wskazuje ID wymagań (US_/FR_/NFR-/UX-), i jest wypchnięta, więc działa pod publicznym linkiem;
4. `docs/MACIERZ_SLEDZENIA.md` (i w razie potrzeby `ADR.md`, `METRYKI.md`) są zaktualizowane;
5. teksty interfejsu trzymają konwencje: „my”, „ty”, bez form zależnych od płci, tytuły w « », bez emotikonów;
6. nic nie jest zmyślone: wyniki z prawdziwych uruchomień, ocena przygotowana przez AI opisana jako taka.

Prompt: każda zmiana promptu A3 wymaga powtórzenia tych samych 11 pytań (`testy/test_runda3.py`, klucz Jakuba) i nie może wydłużyć promptu ponad limit tokenów.

## 10.3 FAQ dla testerów

**Skąd wziąć klucz API?**
Na https://console.groq.com/keys: logowanie kontem Google albo GitHub, bez karty, za darmo. Klucz wklejasz w aplikacji: „Ustawienia” → „Klucz API” → „Gotowe”.

**Czy mój klucz jest bezpieczny?**
Klucz jest tylko w pamięci Twojej sesji na serwerze aplikacji i znika po zamknięciu karty. Nie zapisujemy go w logach ani plikach. Po testach możesz go usunąć w konsoli Groq.

**Aplikacja pokazuje „Zzzz… This app has gone to sleep”.**
Darmowy hosting usypia aplikację po ok. 12 godzinach bez ruchu. Kliknij „Yes, get this app back up” i odczekaj do minuty.

**Chatbot pisze, że trzeba odczekać (limit).**
Darmowy plan Groq ma limit ok. 30 zapytań i 8 tys. tokenów na minutę na model. Jedna wiadomość to zwykle 2 zapytania. Odczekaj tyle, ile podaje komunikat (zwykle do minuty).

**„Klucz jest nieprawidłowy”.**
Sprawdź, czy skopiowano cały klucz (zaczyna się od `gsk_`) i czy nie został usunięty w konsoli Groq.

**Czy mogę podać swoje dane?**
Nie podawaj danych osobowych w rozmowie. Jedyny wyjątek: opcjonalny adres e-mail do odpowiedzi w formularzu „Porozmawiaj z człowiekiem”, po zaznaczeniu zgody. E-mail wysyłasz sam ze swojej poczty.

**Gdzie trafiają rozmowy?**
Do logów aplikacji, z zamaskowanymi adresami e-mail i numerami telefonów. Na serwerze logi znikają przy restarcie, lokalnie są usuwane po 30 dniach. Serwery Streamlit Community Cloud i Groq są poza UE.

**Chatbot nie zna mojej gry.**
Katalog ma 60 gier. Chatbot powie, że gry nie ma, wskaże podobną, jeśli jest, i zaproponuje zgłoszenie brakującej gry zespołowi.
