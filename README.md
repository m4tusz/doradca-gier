# Doradca gier

Chatbot AI, który dobiera grę wideo do czasu, zmęczenia, nastroju, platformy i gustu rozmówcy.
Projekt zespołu Jakuby (Jakub Matuszewski, Jakub Mojski) na zajęcia „Systemy chatbot oparte na sztucznej inteligencji”, 2026/2027.

## Jak uruchomić

1. Zainstaluj Pythona 3.10 lub nowszego (python.org). Sprawdzisz to w terminalu poleceniem `python --version`.
2. Weź darmowy klucz API od Groq: https://console.groq.com/keys (logowanie kontem Google albo GitHub, bez karty płatniczej).
3. Otwórz terminal w folderze `doradca_gier` i wpisz:

   ```
   pip install -r requirements.txt
   streamlit run app.py
   ```

4. W przeglądarce otworzy się okno czatu (http://localhost:8501). Kliknij „Ustawienia” w prawym górnym rogu (albo „Wpisz klucz”), wklej klucz i kliknij „Gotowe”. Potem napisz, ile masz czasu i na czym grasz.

Zatrzymanie: Ctrl+C w terminalu.

Stara wersja bez Streamlita (tylko biblioteka standardowa) nadal działa: `python doradca.py`.

### Test bez klucza (fałszywy model)

W jednym terminalu `python testy/falszywy_serwer.py`, w drugim `DORADCA_API_URL=http://127.0.0.1:8765 streamlit run app.py`.
Jako klucz wpisz cokolwiek (klucz `zly` sprawdza komunikat o złym kluczu). Odpowiedzi atrapy nie są odpowiedziami modelu.

## Jak działa

Droga jednej wiadomości (architektura hybrydowa):

1. **Strażnik wejścia** (reguły): odrzuca za długie wiadomości i próby zmiany roli, bez wywoływania modelu.
2. **Rozpoznanie intencji i encji** (model, `prompty/nlu.md`): zwraca JSON z intencją i slotami.
3. **Pamięć rozmowy**: sloty `czas_min`, `tygodniowo_h`, `zmeczenie`, `nastroj`, `platformy`, gry posiadane, lubiane i odrzucone.
4. **Dyrygent** (kod): dopytuje o brakujące informacje, sprawy spoza zakresu, prośbę o człowieka i trudne sytuacje obsługuje gotowymi tekstami, a prośby o grę kieruje do doboru.
5. **Dobór gier** (kod, bez modelu): filtr po platformie i trybie gry, ranking według czasu, zmęczenia, nastroju i gustu. Gry, które rozmówca już ma, są na pierwszym miejscu.
6. **Odpowiedź** (model, `prompty/prompt_A2.md`, a do porównań `prompt_A.md` albo `prompt_B.md`; wersję wybiera się w oknie czatu): model dostaje tylko wybrane gry jako „Zatwierdzone informacje”.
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
| `dane/obrazki.json` | okładki gier ze sklepu Steam (56 z 60; reszta ma okładkę zastępczą), tworzone skryptem `testy/obrazki_steam.py` |
| `dziennik.py` | zapis logów z maskowaniem danych osobowych i usuwaniem wpisów po 30 dniach |
| `doradca.py` | stara wersja: lokalny serwer bez Streamlita |
| `chatbot.py` | rdzeń chatbota: strażnicy, sloty, dobór gier, walidator, gotowe teksty |
| `llm.py` | połączenie z modelem przez API zgodne z OpenAI |
| `static/index.html` | okno czatu starej wersji |
| `konfiguracja.json` | dostawcy modeli, adres e-mail zespołu (do uzupełnienia), port |
| `dane/katalog_gier.json` | katalog 60 gier ze skalą (też jako `.csv` do Excela) |
| `prompty/` | prompt systemowy A, B i A2 (z kreatora pracowni), prompt rozpoznawania, pełne wersje do testu |
| `testy/` | pytania testowe i skrypty testu A/B (runda 1) oraz A/A2 (runda 2) |
| `logi/` | zapisy rozmów (z czasem odpowiedzi `czas_ms`), ocen i zgłoszeń; tworzone automatycznie, bez kluczy, z maskowaniem e-maili i numerów; wpisy starsze niż 30 dni (`przechowywanie_logow_dni`) są usuwane przy uruchomieniu |

## Test wersji A i B

- **Pracownia promptu systemowego (do oddania):** `testy/pracownia_promptu_Jakuby.json` to stan kreatora ze strony pracowni: zespół, persona, wersje A i B oraz 10 pytań. Prompty `prompty/prompt_A.md` i `prompt_B.md` są wygenerowane tym kreatorem, więc chatbot używa dokładnie tego, co oddajecie.
  1. `DORADCA_KLUCZ=twój_klucz python testy/test_promptu.py` (w Windows PowerShell: `$env:DORADCA_KLUCZ="twój_klucz"; python testy/test_promptu.py`). Skrypt zadaje 10 pytań obu wersjom z pełnym promptem i wpisuje odpowiedzi do pliku. Trwa ok. 20 minut, bo darmowy plan ma limit tokenów na minutę.
  2. Na stronie pracowni: zakładka „Kreator dwóch wersji” → „Wczytaj plik JSON” → wybierz plik.
  3. W zakładce „Test i wnioski” oceńcie każde pytanie, utwórzcie szkic wymagań UX i pobierzcie JSON do oddania.
- **Runda 2 (po uwagach prowadzącej):** wersja A2 to A z wnioskami z testu: przykład z Wiedźminem poleca «The Witcher 3: Wild Hunt», przy problemie z graniem chatbot podaje Centrum Wsparcia (800 70 2222) zamiast przycisku, gry posiadane są pierwsze, a odmowy są w formie „my”. Do testu doszło pytanie 11 „dzięki, super polecenie!” (po pytaniu 1), które sprawdza emotikony w wersji B.
  1. `DORADCA_KLUCZ=twój_klucz python testy/test_runda2.py`: dopisuje odpowiedzi A i B na pytanie 11 w `pracownia_promptu_Jakuby.json` i zadaje 11 pytań wersji A2 w `pracownia_promptu_Jakuby_A2.json` (kolumna A to wersja A z rundy 1). Trwa ok. 15 minut.
  2. Oba pliki wczytuje się na stronie pracowni tak jak w rundzie 1.
- **Test całego chatbota:** `python testy/uruchom_test.py` (klucz tak samo jak wyżej) zapisuje `testy/wyniki_testu.csv`. Pytania 6–10 obsługują w programie gotowe teksty, więc tam A i B się nie różnią.

## Limity darmowego planu Groq

Według zestawienia z października 2026: 30 zapytań na minutę, 1000 na dzień i 8 tys. tokenów na minutę dla `openai/gpt-oss-120b`. Limity są liczone osobno dla każdego modelu, dlatego rozpoznawanie wiadomości idzie do mniejszego `openai/gpt-oss-20b` (`model_nlu` w `konfiguracja.json`), a odpowiedzi pisze `openai/gpt-oss-120b`. Przy przekroczeniu limitu program sam czeka kilka sekund i ponawia zapytanie. Jeśli mimo to pojawi się komunikat o limicie, wystarczy odczekać minutę. Aktualne limity są w konsoli Groq (zakładka Limits).

## Przed publikacją (np. GitHub, LinkedIn)

- Usuń folder `logi/`. Jest też w `.gitignore`.
- Wpisz adres zespołu w `konfiguracja.json` (`kontakt_email`).
- Nie wklejaj klucza API do żadnego pliku.

## Użycie AI w projekcie

Katalog gier, prompty i kod prototypu przygotowano z pomocą asystenta AI (Claude). Zespół sprawdza i poprawia dane oraz odpowiada za decyzje projektowe.
Testy wykonano na symulowanym modelu. Pierwsze uruchomienie z prawdziwym kluczem to sprawdzenie, czy model trzyma się formatu.
