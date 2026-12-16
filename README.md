# Doradca gier

Chatbot AI, który dobiera grę wideo do czasu, zmęczenia, nastroju, platformy i gustu rozmówcy. Poleca wyłącznie gry z własnego katalogu (150 gier).
Projekt zespołu **02_Jakuby** (Jakub Matuszewski, Jakub Mojski) na zajęcia „Systemy chatbot oparte na sztucznej inteligencji”, 2026/2027.

## Oddanie do testów: najważniejsze w skrócie

| | |
| --- | --- |
| **Repozytorium** | https://github.com/m4tusz/doradca-gier (publiczne, gałąź `main`). Wersja do testów: **v1.5** (opisuje ją PRD 1.5; tag w repozytorium: https://github.com/m4tusz/doradca-gier/tree/v1.5; poprzednie wersje do testów: v1.0, v1.1, v1.2, v1.3, v1.4). Pobranie dokładnie tej wersji: `git clone --branch v1.5 https://github.com/m4tusz/doradca-gier.git`. |
| **Platforma i model** | Groq, darmowy plan, API zgodne z OpenAI (`https://api.groq.com/openai/v1`). Odpowiedzi pisze `openai/gpt-oss-120b`, intencje rozpoznaje `openai/gpt-oss-20b`. |
| **Klucz API** | Nie ma go w kodzie ani w repozytorium. Wpisuje się go w oknie aplikacji („Wpisz klucz” albo „Ustawienia” → „Klucz API”) albo w pliku `.env` według wzoru `.env.example` (szczegóły niżej). Darmowy klucz: https://console.groq.com/keys |
| **Baza danych** | `dane/katalog_gier.json`: katalog 150 gier opracowany przez zespół, bez danych osobowych (szczegóły niżej). |
| **Prompt systemowy** | `prompty/prompt_A3.md` (domyślny; w miejsce `{{informacje}}` program wstawia gry wybrane z katalogu); rozpoznawanie intencji: `prompty/nlu.md`. Pełny prompt z katalogiem do testów bez aplikacji: `prompty/prompt_A3_pelny_do_testu.md`. |
| **Narzędzia** | Model ma jedno narzędzie: wyszukiwanie w internecie (`browser_search` w Groqu), tylko przy pytaniach o gry, na które nie odpowie katalog. Aplikacja (nie model) wysyła zgłoszenie e-mailem do zespołu, gdy rozmówca się zgodzi i kliknie przycisk. Nie zapisuje rezerwacji ani kont (szczegóły niżej). |
| **Wersja w internecie** | https://doradca-gier.streamlit.app (ta sama wersja kodu co w `main`; każdy wpisuje własny klucz). |
| **PRD** | [`docs/02_Jakuby_PRD.docx`](docs/02_Jakuby_PRD.docx) (wersja 1.5 z 16.12.2026, opisuje wersję v1.5; poprzednie wersje PRD są pod tagami v1.0, v1.1, v1.2, v1.3, v1.4). Historyjki „musimy mieć” z kryteriami akceptacji i stanem w prototypie: sekcja 5.4. |

## Jak uruchomić krok po kroku

1. Zainstaluj Pythona 3.10 lub nowszego (https://www.python.org). Sprawdzisz to w terminalu: `python3 --version` (Windows: `python --version`).
2. Pobierz projekt i wejdź do jego folderu:

   ```
   git clone https://github.com/m4tusz/doradca-gier.git
   cd doradca-gier
   ```

3. Zainstaluj bibliotekę Streamlit (jedyna zależność; rdzeń chatbota używa tylko biblioteki standardowej Pythona):

   ```
   python3 -m pip install -r requirements.txt
   ```

   Windows: `python -m pip install -r requirements.txt`.
4. Wpisz klucz API, jednym z dwóch sposobów:
   - **plik `.env`:** skopiuj wzór (`cp .env.example .env`, Windows: `copy .env.example .env`), otwórz `.env` w edytorze tekstu i wpisz klucz po znaku `=`, np. `DORADCA_KLUCZ=gsk_...`. Plik `.env` jest w `.gitignore`, więc klucz nie trafi do repozytorium;
   - **w oknie aplikacji:** pomiń ten krok i wklej klucz po uruchomieniu (krok 6).
5. Uruchom aplikację:

   ```
   python3 -m streamlit run app.py
   ```

   Windows: `python -m streamlit run app.py`. Przeglądarka otworzy http://localhost:8501.
6. Jeśli klucz nie jest w `.env`: kliknij „Wpisz klucz” (albo „Ustawienia” w lewym górnym rogu), wklej klucz i kliknij „Gotowe”. Aplikacja od razu sprawdza klucz; zły klucz daje komunikat bez szczegółów technicznych.
7. Napisz, ile masz czasu, na czym grasz i jak się czujesz, np. „mam godzinę po pracy, gram na PC, jestem zmęczony”, albo użyj kafelków „Szybki start”.

Zatrzymanie: Ctrl+C w terminalu. Klucz jest tylko w pamięci sesji aplikacji: nie zapisujemy go w logach ani w żadnym pliku.
Co chatbot umie, czego celowo nie robi i jakie ma ograniczenia: `docs/INSTRUKCJA_DLA_EWALUATOROW.md`.

## Baza danych (katalog gier)

`dane/katalog_gier.json` to jedyne źródło wiedzy chatbota o grach (`dane/katalog_gier.csv` to kopia do podglądu w Excelu; chatbot jej nie czyta).
Zawiera 150 gier: prawdziwe tytuły (chatbot ma polecać gry, które naprawdę istnieją, US_006) z opisem opracowanym przez zespół z pomocą AI.
Fakty (rok, platformy, długość przejścia) pochodzą z HowLongToBeat i sklepów, a tempo, skupienie, przyjazność dla początkujących, długość sesji i nastrój to ocena zespołu według skali opisanej w polu `meta` pliku.
**W bazie nie ma żadnych osób, adresów, numerów ani kont użytkowników.** Dane o rozmowach powstają dopiero w trakcie działania, w folderze `logi/` (z zamaskowanymi adresami e-mail i numerami telefonów, usuwane po 30 dniach, poza repozytorium).

**Rekord testowy.** Żeby dopisać własną grę, dodaj na końcu listy `"gry"` w `dane/katalog_gier.json` obiekt z tymi samymi polami co pozostałe gry i uruchom aplikację ponownie (Ctrl+C, potem `python3 -m streamlit run app.py`). Przykład wymyślonej gry:

```json
{"id": "G091", "tytul": "Latarnia we Mgle", "rok": 2026, "gatunek": "strategiczna, logiczna",
 "platformy": ["PC", "Switch"], "tryb": ["single"], "dlugosc_glowna_h": 4, "dlugosc_pelna_h": 6, "bez_konca": false,
 "sesja_min": 30, "przerwanie": true, "tempo": 1, "skupienie": 2, "dla_poczatkujacych": 1, "nastroj": ["odprezenie"],
 "opis": "Gra testowa: zapalasz latarnie na wyspie i rozwiązujesz proste zagadki.",
 "zrodlo_dlugosci": "", "dlugosc_sprawdzona": false}
```

Wartości pól: `platformy` z listy PC, PlayStation, Xbox, Switch, Mobile; `tryb`: single, co-op, multiplayer; `tempo`, `skupienie`, `dla_poczatkujacych`: 1–3 (1 = spokojne, da się grać zmęczonym, przyjazna początkującym);
`nastroj`: odprezenie, wciagniecie, wyzwanie, emocje, smiech, rywalizacja; `sesja_min`: typowa sesja w minutach. Gra bez okładki dostaje okładkę zastępczą.
Po ponownym uruchomieniu chatbot rozpoznaje tytuł („Latarnia we Mgle, ile trwa?”), a przy prośbie „mam pół godziny, gram na Switchu, chcę spokojną strategię na odprężenie” dobór stawia ją wśród trzech propozycji (dobór w kodzie sprawdzony 11.12.2026 na katalogu 90 gier; na Switchu jest więcej spokojnych gier, więc przy innych prośbach może nie trafić do pierwszej trójki).

## Narzędzia: co chatbot robi poza odpowiadaniem

Model językowy tylko rozpoznaje intencje i pisze tekst odpowiedzi. Gry do polecenia wybiera zwykły kod z katalogu, a walidator sprawdza, czy model polecił tylko te gry. Jedyne narzędzie modelu to wyszukiwanie w internecie (`browser_search` w Groqu), używane tylko przy pytaniach o gry, na które nie odpowie baza (ADR-19).
Poza tekstem aplikacja:
- zapisuje lokalnie logi rozmów, ocen gwiazdkowych i zgłoszeń w `logi/*.jsonl` (bez klucza; adresy e-mail i numery telefonów zamaskowane; wpisy starsze niż 30 dni usuwane);
- profil można zapisać do pliku i wczytać przy następnej wizycie („Ustawienia” → „Rozmowa”): platformy, gatunki, lubiane i posiadane gry, półka; plik zostaje u użytkownika, serwer go nie zapisuje;
- na pytania o fabułę, świat gry, porady, premiery i gry spoza bazy szuka odpowiedzi w internecie i podaje strony z wyszukiwania; gdy to się nie uda, odpowiada opcjonalny model Gemini (jeśli użytkownik wpisze drugi klucz) albo model Groq z ogólnej wiedzy, z zastrzeżeniem pod odpowiedzią (ADR-18, ADR-19);
- przy „Porozmawiaj z człowiekiem” (za zgodą rozmówcy) wysyła zgłoszenie e-mailem do zespołu ze skrzynki zapisanej w sekretach Streamlit (`[smtp]`: serwer, port, użytkownik, hasło aplikacji; wzór w `wysylka.py`). Bez tych sekretów aplikacja nic nie wysyła, tylko otwiera program pocztowy użytkownika z gotową wiadomością (link `mailto:`);
- pozwala pobrać listę gier z „półki” jako plik .txt;
- pokazuje okładki gier, które przeglądarka ładuje ze sklepu Steam, i link do strony gry.

## Wersja w internecie

**https://doradca-gier.streamlit.app** (Streamlit Community Cloud, darmowy plan; aktualizuje się po każdym pushu na `main`).
- Na serwerze nie ma żadnego klucza: każdy wpisuje własny („Wpisz klucz”).
- Aplikacja zasypia po ok. 12 godzinach bez ruchu. Pierwsze otwarcie po przerwie trwa do minuty (przycisk „Yes, get this app back up”).
- Logi rozmów na serwerze są tymczasowe: znikają przy każdym restarcie aplikacji.

## Dla zespołu: testy i narzędzia deweloperskie

### Test bez klucza (fałszywy model)

W jednym terminalu `python testy/falszywy_serwer.py`, w drugim `DORADCA_API_URL=http://127.0.0.1:8765 streamlit run app.py`.
Jako klucz wpisz cokolwiek (klucz `zly` sprawdza komunikat o złym kluczu). Odpowiedzi atrapy nie są odpowiedziami modelu.
Tryby atrapy (`--tryb`): `ok`, `zly_tytul`, `zawsze_zly`, `awaria`, `limit_raz`, `limit_dlugi`, `wolno` (odpowiedź po 15 s), `zawieszony` (po 60 s), `za_duze` (HTTP 413 zawsze), `za_duze_raz` (HTTP 413 przy pierwszym zapytaniu o odpowiedź).

### Testy automatyczne

Przed każdym commitem: `python testy/test_automatyczne.py` (221 testów na atrapie, bez klucza, kilka sekund). Dobór gier na 50 rozmowach „wieczór po pracy”: `python testy/ocena_wieczor.py`. Kontrast kolorów: `python testy/kontrast.py`. Czasy odpowiedzi i oceny z logów: `python testy/raport_logow.py`.

### Czasy oczekiwania (US_020)

Cała odpowiedź na jedną wiadomość (rozpoznanie, odpowiedź modelu, ponowienia) ma 45 s. Po 10 s okno pokazuje „Jeszcze chwilę…”, po 45 s komunikat o awarii z przyciskiem do zespołu. Przy dłuższym limicie zapytań chatbot od razu mówi, ile trzeba odczekać.
Sprawdzenie bez klucza (ok. 1 minuty, po 10 prób na tryb): `python testy/test_czasu.py`.

## Jak działa

Droga jednej wiadomości (architektura hybrydowa):

1. **Strażnik wejścia** (reguły): odrzuca za długie wiadomości i próby zmiany roli, bez wywoływania modelu.
2. **Rozpoznanie intencji i encji** (model, `prompty/nlu.md`): zwraca JSON z intencją i slotami.
3. **Pamięć rozmowy**: sloty `czas_min`, `tygodniowo_h`, `zmeczenie`, `nastroj`, `platformy`, gry posiadane, lubiane i odrzucone.
4. **Dyrygent** (kod): dopytuje o brakujące informacje, sprawy spoza zakresu, prośbę o człowieka i trudne sytuacje obsługuje gotowymi tekstami, a prośby o grę kieruje do doboru.
5. **Dobór gier** (kod, bez modelu): filtr po platformie i trybie gry, ranking według czasu, zmęczenia, nastroju i gustu. Gry, które rozmówca już ma, są na pierwszym miejscu.
6. **Odpowiedź** (model, `prompty/prompt_A3.md`, a do porównań `prompt_A.md`, `prompt_A2.md` albo `prompt_B.md`; wersję wybiera się w ustawieniach, zakładka „Rozmowa”): model dostaje tylko wybrane gry jako „Zatwierdzone informacje”.
7. **Walidator**: każdy polecany tytuł musi pochodzić z wybranych gier. Przy błędzie model dostaje jedną szansę na poprawkę, a potem program odpowiada sam, bez modelu.
8. **Półka z grami** (tylko w pamięci sesji): gry odłożone przyciskiem „Na półkę” nie wracają w propozycjach, a dobór szuka gier do nich podobnych, tak jak dla gier lubianych. Listę można pobrać jako plik .txt.
9. **Strażnik wyjścia**: odpowiedź nie może zawierać fragmentów instrukcji.

Jedna wiadomość to zwykle 2 wywołania modelu.

## Pliki

| Plik | Co zawiera |
| --- | --- |
| `app.py` | okno czatu w Streamlicie (panel z kluczem, czat, oceny, przekazanie do zespołu) |
| `wyglad.py`, `wyglad.css` | wygląd: paleta „nocny salon gier”, efekt szkła, animacje, karty gier z okładkami, podpowiedzi przy tytułach |
| `static/fonts/` | czcionki Manrope i Space Grotesk (licencja SIL OFL 1.1), serwowane z aplikacji zamiast z Google Fonts |
| `dane/obrazki.json` | okładki gier ze sklepu Steam (81 z 90; reszta ma okładkę zastępczą), tworzone skryptem `testy/obrazki_steam.py` |
| `dziennik.py` | zapis logów z maskowaniem danych osobowych i usuwaniem wpisów po 30 dniach |
| `chatbot.py` | rdzeń chatbota: strażnicy, sloty, dobór gier, walidator, gotowe teksty |
| `llm.py` | połączenie z modelem przez API zgodne z OpenAI |
| `konfiguracja.json` | dostawcy modeli, adres e-mail zespołu, okres przechowywania logów |
| `.env.example` | wzór pliku `.env` z pustym miejscem na klucz API (`.env` jest w `.gitignore`) |
| `dane/katalog_gier.json` | katalog 150 gier ze skalą (też jako `.csv` do Excela) |
| `prompty/` | prompt systemowy A, B, A2 i A3 (z kreatora pracowni; domyślny A3), prompt rozpoznawania, pełne wersje do testu |
| `testy/` | testy automatyczne (`test_automatyczne.py`), czasy (`test_czasu.py`), atrapa modelu, test rozpoznawania kluczem (`test_nlu_zestawy.py`), wstrzykiwanie poleceń (`test_wstrzykiwanie.py`, 30 prób), 50 rozmów „wieczór po pracy” (`ocena_wieczor.py`), runda 4 promptu (`test_runda4.py`), kontrast (`kontrast.py`), raport z logów (`raport_logow.py`), skrypty pracowni promptu (rundy 1–3) |
| `docs/` | PRD (`02_Jakuby_PRD.docx`) i materiały do PRD i raportu ER: macierz śledzenia, architektura, decyzje (ADR), UX, metryki, warunki dopuszczenia, instrukcja dla ewaluatorów, zrzuty ekranu |
| `logi/` | zapisy rozmów (z czasem odpowiedzi `czas_ms`), ocen i zgłoszeń; tworzone automatycznie, bez kluczy, z maskowaniem e-maili i numerów; wpisy starsze niż 30 dni (`przechowywanie_logow_dni`) są usuwane przy uruchomieniu |

## Test wersji A i B

- **Pracownia promptu systemowego (do oddania):** `testy/pracownia_promptu_Jakuby.json` to stan kreatora ze strony pracowni: zespół, persona, wersje A i B oraz 10 pytań. Prompty `prompty/prompt_A.md` i `prompt_B.md` są wygenerowane tym kreatorem, więc chatbot używa dokładnie tego, co oddajecie.
  1. `DORADCA_KLUCZ=twój_klucz python testy/test_promptu.py` (w Windows PowerShell: `$env:DORADCA_KLUCZ="twój_klucz"; python testy/test_promptu.py`). Skrypt zadaje 10 pytań obu wersjom z pełnym promptem i wpisuje odpowiedzi do pliku. Trwa ok. 20 minut, bo darmowy plan ma limit tokenów na minutę.
  2. Na stronie pracowni: zakładka „Kreator dwóch wersji” → „Wczytaj plik JSON” → wybierz plik.
  3. W zakładce „Test i wnioski” oceńcie każde pytanie, utwórzcie szkic wymagań UX i pobierzcie JSON do oddania.
- **Runda 2 (po przeglądzie):** wersja A2 to A z wnioskami z testu: przykład z Wiedźminem poleca «The Witcher 3: Wild Hunt», przy problemie z graniem chatbot podaje Centrum Wsparcia (800 70 2222) zamiast przycisku, gry posiadane są pierwsze, a odmowy są w formie „my”. Do testu doszło pytanie 11 „dzięki, super polecenie!” (po pytaniu 1), które sprawdza emotikony w wersji B.
  1. `DORADCA_KLUCZ=twój_klucz python testy/test_runda2.py`: dopisuje odpowiedzi A i B na pytanie 11 w `pracownia_promptu_Jakuby.json` i zadaje 11 pytań wersji A2 w `pracownia_promptu_Jakuby_A2.json` (kolumna A to wersja A z rundy 1). Trwa ok. 15 minut.
  2. Oba pliki wczytuje się na stronie pracowni tak jak w rundzie 1.
- **Runda 3 (po przeglądzie z 2.12.2026):** wersja A3 to A2 z wnioskami z rundy 2: przy problemie z graniem odpowiedź zaczyna się od empatii, a nie od odmowy (z przykładem), na pytanie „czy rozmawiam z człowiekiem?” chatbot mówi, że jest AI, wskazuje przycisk do zespołu i nie pyta o grę (z przykładem), długość gry przelicza zawsze na tygodnie z wyliczeniem, a w „nigdy” są przykłady form męskich. A3 jest w `testy/test_runda3.py` zapisana jako pola kreatora pracowni; `prompty/prompt_A3.md` jest z nich złożony (skrypt to sprawdza).
  1. `DORADCA_KLUCZ="twój_klucz" python testy/test_runda3.py` (Windows PowerShell: `$env:DORADCA_KLUCZ="twój_klucz"; python testy/test_runda3.py`): zadaje wersji A3 te same 11 pytań, z tymi samymi informacjami (katalog z rundy 2), tym samym modelem i ustawieniami. Kolumna A to odpowiedzi A2 z rundy 2, skopiowane bez ponownego pytania. Wynik: `testy/pracownia_promptu_Jakuby_A3.json`. Trwa ok. 12 minut (przerwa ok. minuty między pytaniami). Przerwany test można uruchomić ponownie.
  2. Plik wczytuje się na stronie pracowni tak jak w rundach 1 i 2 i ocenia w zakładce „Test i wnioski” (co najmniej pytania 4, 8 i 9).
  3. Uwaga: pełny prompt A3 ma ok. 7,4 tys. tokenów (A2: ok. 6,8 tys.). Jeśli Groq odrzuci go jako za duży na limit 8 tys. tokenów na minutę, skrypt od razu kończy pracę z wyjaśnieniem.
  4. Pierwszy test A3 (3.12.2026) jest w `testy/pracownia_promptu_Jakuby_A3_v1.json` (prawdziwe odpowiedzi, wersja 1). Po nim A3 dostała poprawki (wersja 2): « » bez mieszanych cudzysłowów, „my” także w pytaniach („czy możemy”), „Na czym grasz?” zamiast „chciałbyś grać”, zakaz przepisywania przykładów i inny przykład przy problemie z graniem. Wersję 2 testuje się tym samym poleceniem; skrypt nie dopisze jej odpowiedzi do pliku z odpowiedziami innej wersji.
  5. Ocena rundy 3 (przygotowana z pomocą AI, przejrzana i potwierdzona przez zespół 9.12.2026) jest w pliku wyników: A3 lepsza w 5 pytaniach, A2 w 2, 3 remisy, 1 pytanie z błędami w obu; wybrana A3, więc aplikacja używa jej domyślnie.
  6. `prompty/prompt_A3_pelny_do_testu.md` to A3 z aktualnym katalogiem (po sprawdzeniu długości w HowLongToBeat), do kolejnych testów. Pełne prompty A, B i A2 zostają jako zapis tego, co testowano wcześniej.
- **Test całego chatbota:** `python testy/uruchom_test.py` (klucz tak samo jak wyżej) zapisuje `testy/wyniki_testu.csv`. Pytania 6–10 obsługują w programie gotowe teksty, więc tam A i B się nie różnią.

## Limity darmowego planu Groq

Według zestawienia z października 2026: 30 zapytań na minutę, 1000 na dzień i 8 tys. tokenów na minutę dla `openai/gpt-oss-120b`. Limity są liczone osobno dla każdego modelu, dlatego rozpoznawanie wiadomości idzie do mniejszego `openai/gpt-oss-20b` (`model_nlu` w `konfiguracja.json`), a odpowiedzi pisze `openai/gpt-oss-120b`. Przy krótkim limicie (do 25 s, jeśli mieści się w 45 s na odpowiedź) program sam czeka i ponawia zapytanie. Przy dłuższym od razu pokazuje komunikat, ile trzeba odczekać. Aktualne limity są w konsoli Groq (zakładka Limits). Komunikat Groq z 15.12.2026 podał dla `openai/gpt-oss-20b` limit 100 zapytań na dzień (nie 1000), więc dzienne limity bywają niższe niż w zestawieniu.

## Klucz API i logi

- Klucz API jest tylko w pamięci sesji aplikacji albo w lokalnym pliku `.env`. Pliki `.env` i `logi/` są w `.gitignore`, więc nie trafiają do repozytorium.
- Test automatyczny sprawdza, że w plikach i historii repozytorium nie ma klucza.

## Użycie AI w projekcie

Katalog gier, prompty i kod prototypu przygotowano z pomocą asystenta AI (Claude). Zespół sprawdza i poprawia dane oraz odpowiada za decyzje projektowe.
Testy automatyczne działają na symulowanym modelu (atrapie). Odpowiedzi w plikach pracowni promptu pochodzą z prawdziwego modelu przez API Groq; oceny rund 3 i 4 przygotowało AI, a zespół je przejrzał i potwierdził.
