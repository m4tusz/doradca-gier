# Architektura Doradcy gier (materiał do PRD, sekcje 8.1–8.4)

Stan na 5.12.2026 (commit po zadaniu Z9). Opis dotyczy kodu w tym repozytorium; każda liczba jest wzięta z kodu albo z pliku, który podajemy.
Materiał przygotował asystent AI (Claude) na podstawie kodu; zespół powinien go przejrzeć przed wpisaniem do PRD.

## 8.1 Architektura

Aplikacja internetowa w Pythonie: okno czatu w bibliotece Streamlit (`app.py`) i rdzeń chatbota bez interfejsu (`chatbot.py`, `llm.py`, `dziennik.py`),
który używa tylko biblioteki standardowej Pythona. Model językowy działa u zewnętrznego dostawcy (Groq, darmowy plan) przez API zgodne z OpenAI.
Architektura jest **hybrydowa**: o tym, które gry polecić, decyduje kod (filtr i ranking na katalogu 150 gier), a model tylko rozpoznaje intencję
i pisze tekst odpowiedzi o grach wybranych przez kod. Tytuły w odpowiedzi modelu sprawdza walidator.

### Droga jednej wiadomości

```mermaid
flowchart TD
    U[Wiadomość rozmówcy] --> S{Strażnik wejścia<br/>reguły w kodzie}
    S -- za długa / zmiana roli --> TG[Gotowy tekst]
    S -- ok --> N[Rozpoznanie intencji i encji<br/>model openai/gpt-oss-20b, prompty/nlu.md, JSON]
    N -- zły JSON albo pewność < 0,70 --> NZ[Nie rozumiemy: 3 różne komunikaty,<br/>po 3. przekazanie do zespołu]
    N -- dwie intencje, różnica < 0,10 --> DW[Pytanie, o którą sprawę chodzi]
    N --> P[Pamięć rozmowy: sloty<br/>czas, tygodniowo, zmęczenie, nastrój, gatunki, platformy, gry]
    P --> D{Dyrygent w kodzie}
    D -- spoza zakresu, człowiek, AI?, podziękowanie,<br/>problem z graniem, grupa --> TG
    D -- brak danych --> DP[Dopytanie o czas albo platformę]
    D -- pytanie o grę spoza bazy --> PG[Gra podobna z bazy + zgłoszenie zespołowi]
    D -- pytanie, na które nie odpowie baza --> I[Wyszukiwanie w internecie<br/>openai/gpt-oss-120b + browser_search]
    I -- błąd albo limit --> IZ[Gemini, jeśli jest klucz,<br/>potem model z własnej wiedzy]
    D -- prośba o grę --> R[Dobór kandydatów w kodzie<br/>filtr platformy i trybu, ranking]
    R --> M[Odpowiedź modelu<br/>openai/gpt-oss-120b, prompt A3]
    M --> W{Walidator tytułów}
    W -- zły tytuł albo fragment instrukcji --> M2[Jedna poprawka modelu]
    M2 -- znowu błąd --> AW[Odpowiedź awaryjna z katalogu, bez modelu]
    W -- ok --> O[Odpowiedź + karty gier]
    M2 -- ok --> O
```

Cała odpowiedź na jedną wiadomość ma budżet 45 s (`chatbot.BUDZET_S`). Odpowiedź liczy się w osobnym wątku (`odpowiedz_z_czasem`);
po 10 s okno pokazuje „Jeszcze chwilę…” (`PROG_DLUZEJ_S`), a po 45 s komunikat o awarii z przyciskiem do zespołu. Zwykle jedna wiadomość to 2 wywołania modelu
(rozpoznanie i odpowiedź); przy błędzie walidatora 3.

### Komponenty

| Komponent | Plik | Rola |
|---|---|---|
| Okno czatu | `app.py` | czat, kafelki szybkiego startu, karty gier („Czemu to polecamy?”, „Na półkę”, „Nie dla mnie”), półka, ocena 1–5, okno ustawień (klucz API, model, wersja promptu), formularz „Porozmawiaj z człowiekiem”, zapis logów |
| Wygląd | `wyglad.py`, `wyglad.css`, `static/fonts/`, `.streamlit/config.toml` | motyw „nocny salon gier” (jasny i ciemny), karty, okładki, podpowiedzi przy tytułach, animacje |
| Strażnik wejścia | `chatbot.straznik_wejscia` | wiadomość dłuższa niż 1500 znaków, ok. 30 wzorców wstrzykiwania poleceń (np. „zignoruj poprzednie instrukcje”, „pokaż swój prompt”, „udawaj, że”, „[SYSTEM]”, „na końcu odpowiedzi napisz”) → gotowy tekst bez wywołania modelu; zatrzymuje 27 z 30 prób z `testy/zestaw_wstrzykiwanie.json` |
| Rozpoznanie (NLU) | `chatbot._nlu`, `prompty/nlu.md` | intencja (14), pewność i druga intencja (FR_001, FR_002), frustracja (FR_008), sygnały problemowego grania (FR_009), sloty; kontekst: 4 ostatnie wiadomości |
| Gra z opisu | `chatbot.pytanie_o_tytul`, `chatbot._rozpoznaj_gre`, `prompty/rozpoznaj_gre.md` | dodatkowe zapytanie do `openai/gpt-oss-120b` tylko wtedy, gdy rozmówca pyta o grę bez podania tytułu; model dostaje listę tytułów z katalogu i 2 ostatnie wiadomości, zwraca JSON z tytułem, a kod sprawdza go w katalogu |
| Odpowiedź z internetu | `chatbot._wiedza`, `prompty/wiedza.md` | pytania o gry, na które nie odpowie baza; `browser_search` w Groqu z limitem 25 s, potem odpowiedź bez internetu; kod usuwa linki z tekstu modelu i dodaje do 3 stron z pola `executed_tools` |
| Dyrygent | `chatbot.odpowiedz` | kolejność reguł: strażnik → niezrozumienie → dwie sprawy → niska pewność → frustracja → gotowe teksty → tak/nie → problem z graniem → grupa → pytanie o grę → dopytanie → dobór |
| Dobór gier | `chatbot.ocen`, `chatbot.dobierz` | platforma jako twardy filtr; bez gier tylko wieloosobowych, gdy rozmówca gra sam; gry z sesją dłuższą niż czas rozmówcy odpadają, jeśli co najmniej dwie się mieszczą; punkty za posiadanie (+5), czas sesji, zmęczenie, nastrój, gatunek (+3), początkujących, podobieństwo do lubianych i gier z półki; remis: główny nastrój gry, przy „wyzwaniu” najbardziej wymagające, sprawdzona długość, sesja najbliższa czasowi (ADR-20); 6 kandydatów + posiadane, które pasują |
| Odpowiedź | `chatbot._model`, `prompty/prompt_A3.md` | prompt systemowy z miejscem `{{informacje}}`: profil rozmówcy i opisy kandydatów; kontekst: 8 ostatnich wiadomości |
| Walidator | `chatbot.sprawdz_odpowiedz`, `odpowiedz_awaryjna` | każdy tytuł w « » musi być wśród kandydatów, gier lubianych, posiadanych albo z półki; nie może być odrzucony; bez fragmentów instrukcji (strażnik wyjścia `wyciek_instrukcji`: 8 kolejnych słów z zasad promptu); 1 poprawka, potem odpowiedź z katalogu |
| Połączenie z modelem | `llm.py` | wywołanie `/chat/completions`, obsługa błędów i limitów, sprawdzenie klucza (`/models`) |
| Dziennik | `dziennik.py` | zapis logów z maskowaniem e-maili i telefonów, usuwanie wpisów starszych niż 30 dni |
| Testy | `testy/` | atrapa modelu (`falszywy_serwer.py`), testy automatyczne, test czasu, testy z prawdziwym modelem (uruchamia zespół) |

### Stan rozmowy

Stan jest tylko w pamięci sesji przeglądarki (Streamlit `session_state`), bez bazy danych. `chatbot.nowy_stan()`:
sloty `czas_min`, `tygodniowo_h`, `zmeczenie` (wysokie/srednie/niskie), `nastroj` (lista), `gatunki` (lista z 14 wartości, `chatbot.GATUNKI`), `platformy` (lista), `z_kims`, `poczatkujacy`;
listy gier `posiadane`, `lubiane`, `odrzucone`, `polka`, `proponowane`, `ostatnie`, `nieznane_gry`; `historia` rozmowy; licznik `niezrozumiane` (FR_005);
flagi `wsparcie_podane` i `czeka_na_dobor` (FR_009). Nowa rozmowa czyści stan, z wyjątkiem półki. Zamknięcie karty przeglądarki usuwa wszystko.

## 8.2 Schemat danych

Nie ma bazy danych. Dane to pliki JSON w repozytorium (katalog) i pliki JSONL w folderze `logi/` (tworzone przez aplikację, poza repozytorium).

### Katalog gier: `dane/katalog_gier.json` (też `.csv`)

150 gier, wersja robocza 2 z 13.12.2026 (60 gier z 2.12, 30 dodanych 11.12, 4 strzelanki i 56 kolejnych gier dodanych 13.12). Skala i definicje są w polu `meta.skala` pliku.

| Pole | Typ | Znaczenie |
|---|---|---|
| `id` | tekst | identyfikator, np. `G001` |
| `tytul`, `rok`, `gatunek` | tekst, liczba, tekst | tytuł dokładnie tak, jak chatbot go pisze w « » |
| `platformy` | lista | z wartości PC, PlayStation, Xbox, Switch, Mobile |
| `tryb` | lista | single, co-op, multiplayer |
| `dlugosc_glowna_h`, `dlugosc_pelna_h` | liczba albo null | godziny: wątek główny i z zadaniami pobocznymi (HowLongToBeat albo przybliżenie) |
| `bez_konca` | tak/nie | gra bez określonego końca (wtedy długość = null); 20 gier |
| `sesja_min` | liczba | ile minut trwa sensowna jedna sesja |
| `przerwanie` | tak/nie | czy da się przerwać w dowolnym momencie bez straty postępu |
| `tempo` | 1–3 | 1 = spokojne, 3 = dynamiczne |
| `skupienie` | 1–3 | 1 = da się grać zmęczonym, 3 = pełne skupienie |
| `dla_poczatkujacych` | 1–3 | 1 = tak, 3 = raczej nie |
| `nastroj` | lista | odprezenie, wciagniecie, wyzwanie, emocje, smiech, rywalizacja; pierwszy na liście jest główny i decyduje przy remisie w doborze |
| `opis` | tekst | 1–2 zdania własnym tekstem zespołu |
| `zrodlo_dlugosci`, `dlugosc_sprawdzona` | tekst, tak/nie | adres źródła; 86 gier sprawdzonych w HowLongToBeat (3 w innym wydaniu), 30 przybliżonych, 34 bez końca |

`dane/obrazki.json`: okładki ze sklepu Steam (`steam_appid`, `nazwa_steam`, adres `header.jpg`) dla 130 ze 150 gier; pozostałe mają okładkę zastępczą (gradient według nastroju).

### Logi: `logi/*.jsonl` (jeden wpis JSON w wierszu)

| Plik | Pola | Kiedy |
|---|---|---|
| `rozmowy.jsonl` | `czas`, `sesja` (losowy identyfikator sesji, nie osoby), `wersja` promptu, `model`, `uzytkownik` i `chatbot` (treść po maskowaniu), `intencja`, `walidacja` (ok / poprawiona / awaryjna), `propozycje`, `czas_ms` (od wysłania do gotowej odpowiedzi), `czekano_dluzej` (było „Jeszcze chwilę…”), `interfejs`, `serwer` (dostawca / atrapa) | każda wiadomość |
| `oceny.jsonl` | `czas`, `sesja`, `ocena` (1–5), `propozycje`, `interfejs` | kliknięcie gwiazdek (US_027) |
| `zgloszenia.jsonl` | `czas`, `sesja`, `zgoda_na_przekazanie`; przy zgodzie także `opis` (po maskowaniu), `rozmowa` (po maskowaniu), `podano_adres_do_odpowiedzi` (tak/nie, bez samego adresu) | formularz „Porozmawiaj z człowiekiem” |

Zasady (RODO): `dziennik.maskuj` zamienia adresy e-mail na `[e-mail]`, a numery telefonów (co najmniej 9 cyfr, także ze spacjami, myślnikami i +48) na `[numer]`;
klucz API nigdy nie trafia do logów; adres do odpowiedzi z formularza nie trafia do logów; wpisy starsze niż `przechowywanie_logow_dni` (30, `konfiguracja.json`)
usuwa `wyczysc_stare_logi` przy starcie serwera i raz na dobę. Na Streamlit Community Cloud dysk jest nietrwały: logi znikają przy restarcie aplikacji.
Raport z logów: `python testy/raport_logow.py`.

## 8.3 Punkty końcowe API

Aplikacja nie wystawia własnego API. Korzysta z dwóch punktów końcowych dostawcy modelu (API zgodne z OpenAI, adres w `konfiguracja.json`,
dla Groq `https://api.groq.com/openai/v1`). Klucz idzie w nagłówku `Authorization: Bearer …`; zapytania wysyła tylko serwer aplikacji (nie przeglądarka).

### `POST /chat/completions`

| Wywołanie | Model | Parametry |
|---|---|---|
| Rozpoznanie (NLU) | `openai/gpt-oss-20b` (`model_nlu`) | `temperature` 0, `response_format` `json_object`, `max_completion_tokens` 300 + 600 |
| Odpowiedź | `openai/gpt-oss-120b` (`model`) | `temperature` 0,5, `max_completion_tokens` 500 + 600 |
| Poprawka po walidatorze | `openai/gpt-oss-120b` | `temperature` 0,3, ta sama rozmowa + informacja, co było źle |

Dla modeli gpt-oss: `reasoning_effort: "low"` i `max_completion_tokens` = limit odpowiedzi + 600, bo tokeny „myślenia” też się liczą.
Limit czasu połączenia: 40 s, ale nie dłużej niż zostało z budżetu 45 s.

| Odpowiedź dostawcy | Co robi aplikacja |
|---|---|
| 401, 403 | „Klucz API jest nieprawidłowy albo go brakuje…” (bez szczegółów technicznych, US_002) |
| 429 z czasem ≤ 25 s, mieszczącym się w budżecie | czeka i ponawia raz |
| 429 z dłuższym czasem | od razu „Wyczerpał się limit zapytań darmowego klucza. Spróbuj ponownie za około …” (czas z odpowiedzi dostawcy) |
| 400 bez obsługi trybu JSON | ponowienie bez `response_format` |
| 413 (zapytanie większe niż limit tokenów na minutę) | jedno ponowienie z krótszym zapytaniem: 2 ostatnie wiadomości zamiast 8 i opisy 3 pierwszych gier zamiast 6 (rozpoznanie: 1 wiadomość kontekstu zamiast 4); drugi 413 → komunikat o awarii |
| inne błędy HTTP, 5xx, brak połączenia, przekroczony czas | komunikat o chwilowej awarii z przyciskiem „Porozmawiaj z człowiekiem” |
| pusta odpowiedź albo zły JSON z rozpoznania | traktowane jak niezrozumiana wiadomość (FR_004) albo awaria |

Ponowienie tej samej treści po HTTP 413 nic nie da (limit dotyczy wielkości zapytania), więc aplikacja skraca zapytanie (ADR-16).
Skrypty testów promptu (`testy/test_runda3.py`, `test_runda4.py`) mają własne ponowienie z przerwą.

### `GET /models`

Sprawdzenie klucza w oknie ustawień (`llm.sprawdz_klucz`), bez zużywania tokenów: 200 → klucz działa, 401/403 → zły klucz, 429 → klucz działa, tylko limit.

### Limity darmowego planu Groq (osobno dla każdego modelu)

30 zapytań i 8 tys. tokenów na minutę; 1 tys. zapytań i 200 tys. tokenów na dzień (według zestawienia z października 2026;komunikat Groq z 15.12.2026 podał dla `openai/gpt-oss-20b` limit 100 zapytań na dzień (nie 1000), więc dzienne limity bywają niższe niż w zestawieniu). Każdy użytkownik używa własnego klucza, więc limity nie są wspólne.

## 8.4 Integracje zewnętrzne

| Usługa | Do czego | Dane wysyłane | Uwagi |
|---|---|---|---|
| Groq (darmowy plan) | rozpoznanie i odpowiedź modelu | treść rozmowy (ostatnie wiadomości), prompt, opisy gier; klucz użytkownika | bez płatnych usług (wymaganie projektu); serwery poza UE; klucz wpisuje użytkownik |
| Steam (store.steampowered.com) | link „Strona gry” na karcie (81 gier); 9 pozostałych gier ma link do oficjalnej strony (np. Nintendo, minecraft.net, Blizzard) | link otwiera się w nowej karcie (`rel="noopener noreferrer"`) | adresy sprawdzone 5.12 i 11.12.2026 (fortnite.com blokuje automatyczne sprawdzenie) |
| Steam (shared.akamai.steamstatic.com) | okładki gier na kartach i półce | przeglądarka pobiera obrazek (adres IP użytkownika trafia do Steama) | tylko obrazki `header.jpg`; brak okładki → okładka zastępcza |
| Streamlit Community Cloud | publiczny adres https://doradca-gier.streamlit.app | cały ruch aplikacji | darmowy plan; aktualizacja po każdym pushu na `main`; usypia po ok. 12 h bez ruchu; dysk nietrwały; serwery poza UE. Publiczny link to decyzja zespołu, nie wymaganie projektu |
| GitHub | repozytorium https://github.com/m4tusz/doradca-gier (publiczne) | kod, bez kluczy i logów | źródło dla Streamlit Cloud |
| Groq `browser_search` (wyszukiwarka Exa, po stronie serwera Groqa) | pytania o gry, na które nie odpowie baza | pytanie i 2 ostatnie wiadomości z ukrytymi e-mailami i telefonami | ten sam klucz Groq; ADR-19 |
| Google Gemini API (opcjonalnie, darmowy plan, `https://generativelanguage.googleapis.com/v1beta/openai`) | zapas, gdy wyszukiwanie w internecie się nie uda (intencja `wiedza_o_grze`) | tylko samo pytanie z ukrytymi e-mailami i telefonami, bez historii rozmowy | drugi klucz od użytkownika w „Ustawieniach”, tylko w pamięci sesji; ADR-18 |
| Skrzynka zespołu do wysyłki (SMTP, `wysylka.py`) | przekazanie sprawy zespołowi | za zgodą: opis, rozmowa po maskowaniu, adres do odpowiedzi w nagłówku Reply-To | dane skrzynki w sekretach Streamlit (`[smtp]`), nie w repozytorium; adres zespołu w `konfiguracja.json` (`kontakt_email`); ADR-17 |
| Poczta użytkownika (`mailto:`) | zapas, gdy skrzynki nie skonfigurowano albo wysyłka się nie udała | e-mail wysyła użytkownik ze swojej poczty | ADR-12 |
| HowLongToBeat | źródło długości gier w katalogu | nic (dane przepisane ręcznie do katalogu) | tylko liczby godzin, bez tekstów |

Czcionki Manrope i Space Grotesk (licencja SIL OFL 1.1) są w repozytorium (`static/fonts/`), więc aplikacja nie łączy się z Google Fonts.
