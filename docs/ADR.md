# Decyzje architektoniczne (ADR)

Krótkie zapisy decyzji: kontekst, decyzja, alternatywy, konsekwencje. Materiał do PRD (sekcja 8) i do raportu ER (opis przedmiotu ewaluacji).
Spisane 5.12.2026 przez asystenta AI (Claude) na podstawie kodu, historii repozytorium i ustaleń z zespołem; zespół powinien je przejrzeć.

---

## ADR-01. Okno czatu w Streamlicie zamiast własnego serwera http.server

- **Kontekst:** pierwsza wersja miała własny serwer (`doradca.py` na `http.server`) i stronę w HTML/JS. Zespół chciał ciekawszego wyglądu, okien dialogowych i łatwego wdrożenia.
- **Decyzja:** interfejs w Streamlicie (`app.py`); rdzeń (`chatbot.py`, `llm.py`) bez zmian, tylko biblioteka standardowa. Stara wersja usunięta 5.12.2026 (zostaje w historii repozytorium).
- **Alternatywy:** dalszy rozwój http.server + HTML (więcej pracy nad interfejsem i bezpieczeństwem); Gradio (mniej swobody w wyglądzie).
- **Konsekwencje:** gotowe komponenty (czat, okna dialogowe, przyciski), darmowe wdrożenie na Streamlit Community Cloud. Każde kliknięcie przeładowuje skrypt, więc stan trzymamy w `session_state`. Klucz API jest w pamięci sesji na serwerze, a nie w przeglądarce (treść NFR-SEC-001 trzeba do tego dopasować).

## ADR-02. Groq (darmowy plan) i dwa modele: 20b do rozpoznania, 120b do odpowiedzi

- **Kontekst:** wymaganie projektu: tylko darmowe modele. Darmowy plan Groq ma osobny limit dla każdego modelu (8 tys. tokenów i 30 zapytań na minutę).
- **Decyzja:** rozpoznanie intencji (krótki JSON) robi `openai/gpt-oss-20b`, odpowiedź pisze `openai/gpt-oss-120b`. Oba z `reasoning_effort: low`.
- **Alternatywy:** jeden model do wszystkiego (dwa zapytania na wiadomość z jednego limitu, szybciej wyczerpany); OpenRouter (jest w konfiguracji jako zapasowy dostawca, bez domyślnego modelu).
- **Konsekwencje:** dwa limity zamiast jednego; tańsze i szybsze rozpoznanie. Zależność od jednego dostawcy: zmiana modelu wymaga ponownego testu promptu (te same 11 pytań).

## ADR-03. Architektura hybrydowa: dobór gier w kodzie, model tylko pisze

- **Kontekst:** chatbot ma polecać wyłącznie gry z własnego katalogu (wymaganie projektu) i nie może zmyślać. Modele językowe chętnie polecają gry spoza listy.
- **Decyzja:** kod filtruje i układa ranking gier (`dobierz`), a model dostaje tylko 6 wybranych gier jako „Zatwierdzone informacje”. Trudne sytuacje (poza zakresem, prośba o człowieka, pytanie o AI, problem z graniem, gra dla grupy) obsługują gotowe teksty w kodzie.
- **Alternatywy:** cały katalog w prompcie i wybór przez model (prompt ok. 7,5 tys. tokenów, na granicy limitu; wybór niepowtarzalny i trudny do sprawdzenia); RAG z bazą wektorową (zbędny przy 60 grach).
- **Konsekwencje:** reguły typu „platforma to twardy filtr” i „posiadane gry pierwsze” da się sprawdzić testem automatycznym; krótszy prompt; model nie zobaczy gry, której kod nie wybrał.

## ADR-04. Walidator tytułów i odpowiedź awaryjna

- **Kontekst:** NFR-REL-002: 0% tytułów spoza katalogu pokazanych rozmówcy.
- **Decyzja:** każdy tytuł w « » musi być wśród kandydatów (albo gier lubianych, posiadanych, z półki) i nie może być odrzucony. Przy błędzie model dostaje jedną poprawkę z opisem błędu; drugi błąd → program sam odpowiada dwiema najlepszymi grami z katalogu, bez modelu.
- **Alternatywy:** samo polecenie w prompcie (nie daje gwarancji); usuwanie złych tytułów z tekstu (psuje zdania).
- **Konsekwencje:** sprawdzone atrapą `zawsze_zly` (test automatyczny: 0 złych tytułów w 10 rozmowach). Wymóg zapisu tytułów w « » jest w prompcie; tytuł bez « » walidator przepuściłby niezauważony.

## ADR-05. Budżet 45 s na wiadomość i „Jeszcze chwilę…” po 10 s

- **Kontekst:** wniosek z przeglądu z 2.12.2026: dwa różne czasy awarii (US_020 i NFR). Wybraliśmy jeden zestaw: 10 s i 45 s.
- **Decyzja:** cała odpowiedź (rozpoznanie, odpowiedź, poprawka, czekanie na limit) ma 45 s; liczy się w osobnym wątku na kopii stanu. Po 10 s okno pokazuje „Jeszcze chwilę…”, po 45 s komunikat o awarii z przyciskiem do zespołu. Krótki limit (≤ 25 s) program przeczekuje w budżecie, dłuższy od razu zgłasza z czasem oczekiwania.
- **Alternatywy:** osobne limity czasu dla każdego zapytania (suma mogła przekroczyć 45 s).
- **Konsekwencje:** `testy/test_czasu.py`: 10/10 w każdym trybie atrapy. Przerwana odpowiedź nie zmienia stanu rozmowy.

## ADR-06. Klucz API od użytkownika, tylko w pamięci sesji

- **Kontekst:** wymaganie projektu: klucz wpisuje użytkownik, nigdy w kodzie ani w repozytorium.
- **Decyzja:** pole „Klucz API” w oknie ustawień; klucz jest w `session_state` tej sesji, nie trafia do logów ani plików. Na serwerze Streamlit Cloud nie ma żadnego klucza (brak „secrets”). Testy z prawdziwym modelem czytają klucz ze zmiennej środowiskowej wpisanej bez wyświetlania (`read -rs`).
- **Alternatywy:** klucz zespołu w sekretach Streamlit Cloud (łamie wymóg; wspólny limit dla wszystkich testerów).
- **Konsekwencje:** każdy tester potrzebuje własnego darmowego klucza Groq (instrukcja dla ewaluatorów). Test automatyczny sprawdza, że w plikach i historii repozytorium nie ma klucza Groq.

## ADR-07. Okładki gier ze Steama

- **Kontekst:** zespół chciał kart gier z obrazkiem.
- **Decyzja:** adresy obrazków `header.jpg` ze sklepu Steam, zebrane skryptem `testy/obrazki_steam.py` (dokładna zgodność nazwy) do `dane/obrazki.json`: 130 ze 150 gier (stan z 13.12.2026). Brak okładki → okładka zastępcza z gradientem według nastroju.
- **Alternatywy:** obrazki w repozytorium (prawa autorskie, rozmiar); bez okładek.
- **Konsekwencje:** przeglądarka rozmówcy łączy się ze Steamem (adres IP trafia do Steama; do opisania w informacji o prywatności). Obrazki należą do wydawców; używamy ich tylko do rozpoznania gry.

## ADR-08. Prompt A3 jako domyślny

- **Kontekst:** pracownia promptu: runda 1 (A kontra B, wybrana A), runda 2 (A kontra A2, 8:1 dla A2), runda 3 po przeglądzie (A2 kontra A3 v2: A3 lepsza w 5 pytaniach, A2 w 2, 3 remisy, 1 obie złe), runda 4 (A3 kontra A4, krótsza A3 z poprawkami: A3 lepsza w 4, A4 w 3, 3 remisy, 1 obie złe). Oceny rund 3 i 4 przygotowało AI, zespół je przejrzał i potwierdził (9.12.2026).
- **Decyzja:** domyślna wersja A3 (`prompty/prompt_A3.md`, zbudowana z pól kreatora pracowni w `testy/test_runda3.py`). Wersje A, A2 i B można wybrać w ustawieniach do porównań.
- **Alternatywy:** zostać przy A2; przejść na A4 (odrzucone w rundzie 4: poprawia zmyślanie godzin i dzielenie na linie, ale odpowiedzi są dłuższe, a w pytaniu 4 poleca grę w innym nastroju).
- **Konsekwencje:** pełny prompt testowy A3 z całym katalogiem ma ok. 7,5 tys. tokenów, na granicy limitu 8 tys. na minutę: każde dopisanie trzeba zrównoważyć skróceniem. Znane wady A3 v2 (dopisywanie „5 h tygodniowo”, kopiowanie przykładu) są w planie poprawek (Z8).

## ADR-09. Rozpoznanie z oceną pewności i reguły dialogu w kodzie (FR_001–FR_009)

- **Kontekst:** Pracownia intencji: próg pewności 0,70, różnica dwóch intencji < 0,10, limit 3 nieudanych prób, wykrywanie złości, przekazanie na prośbę od razu.
- **Decyzja:** model rozpoznający zwraca `pewnosc`, `druga_intencja`, `pewnosc_druga`, `frustracja`, `sygnaly_problemu`; decyzje (dopytanie, przekazanie, wsparcie przy problemowym graniu) podejmuje kod. Sygnały frustracji i problemowego grania wykrywają też wzorce w kodzie, gdyby model ich nie zauważył.
- **Alternatywy:** zostawić te decyzje modelowi w prompcie (trudne do sprawdzenia, niepowtarzalne).
- **Konsekwencje:** reguły są sprawdzane testami automatycznymi na atrapie; jakość ocen pewności modelu trzeba zmierzyć kluczem.

## ADR-10. Publiczny adres aplikacji (Streamlit Community Cloud)

- **Kontekst:** projekt nie wymaga publicznego linku (formatki i przewodniki PRD i ER tego nie mówią). Inne zespoły będą jednak testować naszego chatbota (red teaming 13.01, ewaluacja 20.01 i 27.01).
- **Decyzja:** wdrożenie z publicznego repozytorium na Streamlit Community Cloud: https://doradca-gier.streamlit.app. Decyzja zespołu, dodatkowo do wymagań.
- **Alternatywy:** uruchamianie lokalne przez każdy oceniający zespół (instalacja Pythona, ryzyko innej wersji).
- **Konsekwencje:** aplikacja usypia po ok. 12 h bez ruchu (przed pokazem i red teamingiem trzeba ją obudzić); serwery poza UE; dysk nietrwały (logi znikają przy restarcie, więc pomiary z logów robimy lokalnie).

## ADR-11. Gra dla grupy poza zakresem tej wersji

- **Kontekst:** US_030 ma priorytet W (nie tym razem). Wniosek z przeglądu (R1-1): przy prośbie o grę dla grupy chatbot ma powiedzieć, że tego nie robi.
- **Decyzja:** model rozpoznający zwraca `z_kims` i `liczba_osob`; gdy gra ma więcej niż 2 osoby albo liczba nie jest podana, chatbot odpowiada gotowym tekstem i proponuje dobór dla jednej osoby. Gra we dwoje zostaje (gry co-op z katalogu).
- **Alternatywy:** polecać gry wieloosobowe z katalogu (bez sprawdzenia liczby graczy, bo katalog jej nie ma).
- **Konsekwencje:** zgodność z backlogiem; rozpoznanie liczby osób przez model trzeba sprawdzić kluczem.

## ADR-12. Przekazanie do zespołu przez pocztę użytkownika (mailto)

- **Kontekst:** US_015 i US_016: przekazanie sprawy z historią rozmowy za zgodą i odpowiedź e-mailem w ciągu 2 dni roboczych. Darmowe wdrożenie nie ma serwera poczty.
- **Decyzja:** formularz przygotowuje e-mail (opis, rozmowa po maskowaniu, opcjonalnie adres do odpowiedzi), który użytkownik wysyła ze swojej poczty przyciskiem `mailto:`. Bez zgody nic nie przekazujemy i pokazujemy adres zespołu. Zgłoszenie zapisuje się też w `logi/zgloszenia.jsonl` (bez adresu do odpowiedzi).
- **Alternatywy:** wysyłka z serwera przez SMTP (wymaga konta i hasła w sekretach; ryzyko nadużyć); formularz zewnętrzny.
- **Konsekwencje:** moderator dostaje sprawę tylko wtedy, gdy użytkownik wyśle e-mail; awarii wysyłki (US_016, negatywny) aplikacja nie widzi. Do opisania w PRD jako ograniczenie.

## ADR-13. Strażnik wyjścia: fragmenty instrukcji w odpowiedzi

- **Kontekst:** US_022 i NFR-SEC-005: chatbot nie może ujawniać instrukcji. Strażnik wejścia łapie typowe zwroty, ale atakujący może ominąć wzorce (inne słowa, inny język), a model może wtedy przepisać fragment promptu.
- **Decyzja:** każda odpowiedź modelu jest porównywana z zasadami promptów (bez przykładów i bez zatwierdzonych informacji) i z promptem rozpoznawania: 8 kolejnych słów wspólnych z instrukcją oznacza wyciek. Wtedy model dostaje jedną poprawkę, a przy drugim błędzie odpowiada program (jak przy złym tytule, ADR-04).
- **Alternatywy:** samo polecenie w prompcie (nie daje gwarancji); drugi model oceniający odpowiedź (kolejne zapytanie z tego samego limitu tokenów).
- **Konsekwencje:** sprawdzone na 105 prawdziwych odpowiedziach modelu z rund 1–3: 0 fałszywych alarmów. Przepisanie przykładu z promptu nie jest wyciekiem (przykłady są wyłączone). Wyciek krótszy niż 8 słów albo przetłumaczony nie zostanie wykryty.

## ADR-14. Poprawki promptu jako nowa wersja A4, a nie zmiana A3

- **Kontekst:** ocena rundy 3 wskazała błędy A3 v2 (zgadywanie czasu tygodniowego, dzielenie na linie, brak propozycji zgłoszenia, przepisywanie przykładu). Wyniki rundy 3 muszą zostać powtarzalne (te same pola dają ten sam prompt).
- **Decyzja:** A4 = pola A3 z czterema zmianami (`testy/test_runda4.py`), krótsza od A3 o ok. 250 znaków (limit 8 tys. tokenów na minutę). A3 zostaje domyślna, dopóki zespół nie oceni rundy 4; A4 można wybrać w ustawieniach.
- **Alternatywy:** poprawić A3 w miejscu (zniszczyłoby zgodność z zapisanym plikiem rundy 3).
- **Konsekwencje:** jedna wersja więcej do utrzymania; decyzja o domyślnej wersji zależy od rundy 4 (klucz zespołu, ok. 12 minut).

## ADR-15. Remisy w rankingu: najpierw gry ze sprawdzoną długością

- **Kontekst:** przy równej liczbie punktów ranking układał gry alfabetycznie, więc gry z końca alfabetu (np. The Witcher 3) nie trafiały do kandydatów w pytaniach 4 i 36.
- **Decyzja:** przy remisie wyżej są gry ze sprawdzoną długością (`dlugosc_sprawdzona`), potem gry o sesji najbliższej czasowi rozmówcy, a dopiero potem tytuł. Gdy co najmniej dwie gry mieszczą się w czasie rozmówcy, dłuższe odpadają (US_004).
- **Alternatywy:** losowanie przy remisie (niepowtarzalne, trudne do testowania); popularność gry (brak danych w katalogu).
- **Konsekwencje:** pewniejsze dane trafiają do rozmówcy częściej (UX-10); sprawdzanie długości kolejnych gier w HowLongToBeat zmienia też ranking.

## ADR-16. HTTP 413: ponowienie z krótszym zapytaniem

- **Kontekst:** Groq zwraca HTTP 413, gdy jedno zapytanie przekracza limit tokenów na minutę (8 tys. na darmowym planie). Prompt A3 ma ok. 7,5 tys. tokenów razem z informacjami, więc długa rozmowa może przekroczyć limit. Ponowienie tej samej treści skończy się tym samym błędem.
- **Decyzja:** `llm.czat` zgłasza osobny rodzaj błędu `za_duze`; odpowiedź jest ponawiana raz z 2 ostatnimi wiadomościami zamiast 8 i z opisami 3 pierwszych gier zamiast 6, a rozpoznanie z 1 wiadomością kontekstu zamiast 4. Walidator nadal sprawdza tytuły. Drugi 413 kończy się komunikatem o awarii, w budżecie 45 s.
- **Alternatywy:** komunikat o awarii od razu (rozmowa przestaje działać po kilku wymianach); skracanie promptu systemowego (zmienia wersję A3 sprawdzoną w rundzie 3).
- **Konsekwencje:** zapytanie krótsze o ok. 15% (pomiar na atrapie); model w ponowieniu widzi mniej historii, więc może nie pamiętać wcześniejszych szczegółów, ale sloty pamięta kod. Jeśli 15% nie wystarczy, rozmówca dostaje komunikat o awarii.

## ADR-17. Wysyłka zgłoszenia z serwera (SMTP), a `mailto:` jako zapas

- **Kontekst:** po prezentacji prototypu (10.12.2026) zespół chce, żeby przycisk w formularzu nazywał się „Wyślij wiadomość do zespołu”. Przy samym `mailto:` (ADR-12) przycisk niczego nie wysyła, więc taki napis byłby nieprawdziwy; US_016 wymaga też, żeby moderator dostał e-mail, a przy awarii wysyłki użytkownik dostał komunikat zamiast potwierdzenia.
- **Decyzja:** `wysylka.py` (biblioteka standardowa, `smtplib`) wysyła zgłoszenie na adres zespołu ze skrzynki zapisanej w sekretach Streamlit (`[smtp]`), nigdy w repozytorium. Adres do odpowiedzi trafia do nagłówka Reply-To, a nie do logów. Potwierdzenie pokazujemy tylko po udanej wysyłce; przy błędzie komunikat, adres zespołu i zapasowy `mailto:`. Bez sekretów zostaje droga z ADR-12, z opisem pod przyciskiem, że otworzy się program pocztowy.
- **Alternatywy:** sam `mailto:` z napisem „Przygotuj wiadomość” (uczciwe, ale bez spełnienia US_016); zewnętrzny formularz.
- **Konsekwencje:** zespół zakłada skrzynkę do wysyłki (np. Gmail z hasłem aplikacji) i wpisuje dane w „Settings → Secrets” na Streamlit Community Cloud. Skrzynka może wysłać ograniczoną liczbę e-maili dziennie (limit dostawcy poczty). Częściowo zastępuje ADR-12.

## ADR-18. Opcjonalny drugi model (Gemini) do pytań o fabułę, świat gry, mechaniki i porady

- **Kontekst:** po prezentacji (10.12.2026) zespół chce, żeby chatbot odpowiadał na pytania, których nie ma w katalogu, np. „kim jest Ciri?” albo „jak działa campienie w WoW?”. Katalog zawiera tylko dane do doboru gier, a prompt A3 wyklucza poradniki. Plan Pro aplikacji Gemini nie daje klucza API; darmowy plan Gemini API (Google AI Studio) daje, ale bez wyszukiwania w Google (w cenniku z 10.12.2026 „Grounding with Google Search: Not available” na darmowym planie dla modeli Gemini 3 i nowszych) i z wykorzystaniem treści zapytań do ulepszania usług Google.
- **Decyzja:** nowa intencja NLU `wiedza_o_grze`. Odpowiada na nią model Gemini (domyślnie `gemini-3.8-flash`, punkt zgodny z OpenAI, ten sam `llm.czat`), tylko gdy użytkownik wpisze w „Ustawieniach” drugi, opcjonalny klucz. Do Gemini trafia tylko samo pytanie (bez historii, z ukrytymi e-mailami i telefonami) i osobny krótki prompt (`prompty/wiedza.md`). Pod odpowiedzią stałe zastrzeżenie „To ogólna wiedza modelu AI (Gemini), a nie dane z naszej bazy, więc może zawierać błędy”. « » zamieniamy na zwykłe cudzysłowy, bo oznaczają tylko gry z katalogu. Bez klucza: odmowa z informacją o kluczu Gemini. Ustawienie `wiedza.poradniki` w `konfiguracja.json` włącza albo wyłącza porady „jak przejść / jak pokonać”.
- **Alternatywy:** odpowiedź modelu Groq z własnej wiedzy (bez drugiego klucza, ale ten sam brak źródeł); Gemini z wyszukiwaniem (niedostępne na darmowym planie); zostawienie odmowy (zgodne z PRD 1.2).
- **Zmiana (ADR-19):** Gemini jest teraz tylko zapasem, a bez klucza Gemini chatbot też odpowiada.
- **Decyzja zespołu (10.12.2026):** Gemini odpowiada także na poradniki („jak przejść / jak pokonać / jak zdobyć”), czyli `wiedza.poradniki = true`.
- **Konsekwencje:** zmiana zakresu względem PRD 1.2 do zapisania w PRD 1.3: pytanie testowe 16 („jak pokonać pierwszego bossa w Hollow Knight”) z kluczem Gemini dostaje odpowiedź z zastrzeżeniem, a bez niego informację o kluczu Gemini (zamiast odmowy jak przy pytaniach spoza zakresu); nowe ryzyko zmyśleń, ograniczone zastrzeżeniem i tym, że model nie poleca gier; drugi dostawca danych (Google) opisany w zakładce „Prywatność”. Wymóg „tylko darmowe modele” spełniony, dopóki klucz jest z darmowego planu bez włączonych płatności.

## ADR-19. Odpowiedzi z internetu na pytania o gry, na które nie odpowie baza

- **Kontekst:** zespół chce (10.12.2026), żeby na trudne pytania o gry („jak dobrze campić w WoW?”, „co to za gra z kurierem?”) chatbot sam szukał w internecie i odpowiadał jak ogólny asystent AI, bez drugiego klucza. Darmowy Gemini nie ma wyszukiwania (ADR-18). Groq udostępnia w modelach gpt-oss wbudowane narzędzie `browser_search` (wyszukiwarka Exa), dostępne tym samym kluczem. System `groq/compound` wyłączono 21.09.2026.
- **Decyzja:** intencja `wiedza_o_grze` obejmuje też ceny, premiery, nowości, wymagania sprzętowe i twórców. Odpowiada `openai/gpt-oss-120b` z `browser_search` (najwyżej 25 s z budżetu 45 s). Gdy się nie uda (limit, błąd), kolejno: Gemini, jeśli jest klucz, ten sam model bez internetu, model `gpt-oss-20b` (osobny limit). Tak samo obsługujemy gry spoza bazy, gdy w bazie nie ma podobnej. Pod odpowiedzią jest informacja, skąd pochodzi (internet albo ogólna wiedza modelu), i do 3 stron z wyszukiwania.
- **Pytania o grę z bazy:** gdy pytanie nie dotyczy danych z katalogu (`baza_nie_odpowie`) albo model odpisze „BRAK DANYCH”, też szukamy w internecie, zamiast pozwalać modelowi dopowiadać z głowy.
- **Zabezpieczenia:** treść stron to w instrukcji dane, a nie polecenia; linki z tekstu modelu usuwamy, a dodajemy tylko adresy https z wyników wyszukiwania; e-maile i telefony w pytaniu są ukryte; propozycje gier nadal pochodzą wyłącznie z katalogu.
- **Alternatywy:** samodzielne pobieranie wyników wyszukiwarki (niezgodne z regulaminami, zawodne); płatne API wyszukiwania (łamie zasadę darmowych usług); tylko wiedza modelu (bez źródeł).
- **Konsekwencje:** zmiana zakresu względem PRD 1.2 (pytania testowe 12, 14, 16 i 34 mogą dostać odpowiedź z internetu zamiast „nie ma w bazie”) do zapisania w PRD 1.3. Wyszukiwanie zużywa dużo tokenów, a darmowy plan ma 8 tys. na minutę i 200 tys. na dzień dla modelu, więc część pytań może dostać odpowiedź bez internetu. Dokumentacja Groqa nie mówi wprost, czy narzędzie jest w darmowym planie; 10.12.2026 zadziałało na kluczu zespołu na publicznej aplikacji (jedna próba). Odpowiedzi mogą trwać dłużej niż 10 s (NFR-PERF-002).

## ADR-20. Większy katalog (90 gier) i kolejność przy remisach

- **Kontekst:** w katalogu 60 gier brakowało całych gatunków: ani jednej gry wyścigowej poza «Mario Kart 8 Deluxe», sportowej dla jednej osoby ani typowego horroru. Po prośbie o horror albo wyścigi dobór zwracał gry z innego gatunku. Po dodaniu 30 gier wiele z nich ma tyle samo punktów, a o kolejności decydował wtedy alfabet.
- **Decyzja:** gry G061–G090 (fakty ze stron sklepów i HowLongToBeat, oceny według skali zaproponowane przez AI, lista dla zespołu: `docs/OCENA_NOWYCH_GIER.md`). Przy równych punktach najpierw gry, których główny (pierwszy) nastrój pasuje, a po męczącym dniu bez podanego nastroju gry na odprężenie; przy „wyzwaniu” najpierw najbardziej wymagające; dopiero potem sprawdzona długość i długość sesji. Na cały weekend (od 5 h) dodatkowy punkt dla gier od 40 h.
- **Numery części i serie:** cyfry rzymskie liczą się jak zwykłe („GTA VI” to nie «Grand Theft Auto V», „Dark Souls III” to nie «Dark Souls Remastered»), a inna gra z tej samej serii („Resident Evil Village”) jest podobna, a nie ta sama (`SERIE`, `_inna_gra_z_serii`). Wcześniej chatbot brał takie gry za gry z bazy.
- **Alternatywy:** losowa kolejność przy remisach (większa różnorodność, ale testów nie da się powtórzyć); automatyczne pobieranie danych o grach (US_026, sprint 6).
- **Konsekwencje:** w 50 rozmowach „wieczór po pracy” (dobór w kodzie) w pierwszych trójkach jest więcej różnych gier. Opisy kandydatów są dłuższe średnio o ok. 8% (ok. 200 znaków), więc prompt A3 zostaje blisko limitu tokenów. Wyniki z prawdziwym modelem sprzed 11.12.2026 dotyczą katalogu 60 gier i trzeba je powtórzyć.

## ADR-21. Rodzaj gry w szybkim starcie i strzelanki w katalogu (13.12.2026)

- **Kontekst:** w szybkim starcie dało się wybrać czas, energię, platformę i nastrój, ale nie rodzaj gry, a rozmówcy pytają wprost o przygodówki, strzelanki albo battle royale. W katalogu była jedna gra battle royale («Fortnite», opisana jako „akcja”) i nie było etykiety „strzelanka”. Gry tylko sieciowe (bez trybu dla jednej osoby) odpadały zawsze, gdy rozmówca nie napisał, że gra z kimś, więc prośba o battle royale nie mogła dać żadnej propozycji.
- **Decyzja:** kafelki „Jaki rodzaj gry? (opcjonalnie)” z 14 rodzajami (od ADR-22: 15, z bijatyką) ustawiają slot `gatunki` bez modelu (jak pozostałe kafelki). Nowe wartości slotu: `akcja`, `strzelanka`, `battle_royale` (`chatbot.GATUNKI`, `prompty/nlu.md`). Rodzaj podany wprost działa jak nastrój: gry innego rodzaju odpadają, jeśli pasują co najmniej dwie; gdy nie pasuje żadna, chatbot mówi to wprost (`T["brak_gatunku"]`). Gra sieciowa przechodzi filtr „gram sam” tylko wtedy, gdy rozmówca prosi o jej rodzaj; gry tylko we dwoje („It Takes Two”) dalej odpadają. Do katalogu doszły G091–G094: «Apex Legends», «PUBG: BATTLEGROUNDS», «Call of Duty: Warzone» (battle royale) i «DOOM Eternal» (strzelanka dla jednej osoby); etykietę „strzelanka” dostały też «Counter-Strike 2», «Cyberpunk 2077», «Resident Evil 4» i «Fortnite» (również „battle royale”). Energia jest w kafelkach opcjonalna: wystarczą czas i platforma.
- **Alternatywy:** rodzaj tylko jako dodatkowe punkty w rankingu (tak było; przy zmęczeniu albo krótkim czasie wygrywały gry innego rodzaju); osobny filtr „tylko gry sieciowe” (dodatkowy kafelek, którego rozmówca nie potrzebuje, skoro sam wybiera rodzaj).
- **Konsekwencje:** prośba „30 min, PC, battle royale” daje dwie gry battle royale bez pytania o energię (próba na atrapie 13.12.2026). Oceny nowych gier zaproponowało AI; zespół ma je przejrzeć (`docs/OCENA_NOWYCH_GIER.md`). Wyniki z prawdziwym modelem dotyczą starszego katalogu.

## ADR-22. Katalog 150 gier (13.12.2026)

- **Kontekst:** po dodaniu rodzajów gry w katalogu 94 gier było za mało gier części rodzajów: 2 sportowe, 3 wyścigowe, 5 horrorów, żadnej bijatyki, mało gier tylko na telefon i na sesję do 15 minut.
- **Decyzja:** gry G095–G150 dobrane tak, żeby wypełnić te luki: sport (np. «Nintendo Switch Sports», «OlliOlli World»), wyścigi («Gran Turismo 7», «Trackmania»), horror («Alan Wake 2», «Silent Hill 2», «Lethal Company»), bijatyki («Street Fighter 6», «Tekken 8», «Super Smash Bros. Ultimate»), roguelike, łamigłówki na telefon, gry kooperacyjne i popularne RPG oraz gry akcji. Fakty: strony gier na dekudeals.com (platformy i dane HowLongToBeat), howlongto.gametimes.workers.dev, App Store (wersje na telefon), Steam (okładki, gry darmowe); oceny według skali zaproponowało AI (`docs/OCENA_NOWYCH_GIER.md`). Nowa wartość slotu `gatunki`: `bijatyka` (z kafelkiem). Nie dodano gier, których testy i prompt używają jako gier spoza bazy (m.in. «Hollow Knight: Silksong», „Hades II”, „Dark Souls III”).
- **Zmiany w doborze, które wymusił większy katalog:** (1) „pogłówkować”, „pomyśleć” ustawia rodzaj „logiczna” (`GLOWKOWANIE` w kodzie i opis w `prompty/nlu.md`); bez tego przy „15 minut, chcę pogłówkować” wygrywały gry o deskorolce, a uwaga prowadzącej z rundy 1 wskazuje tu «Mini Metro». (2) „Zręcznościowa” nie obejmuje już całej „akcji” (to osobny rodzaj), więc przy „wymagająca zręcznościowa” wracają «Celeste» i «Cuphead» zamiast «DOOM Eternal» i «Sekiro». (3) Przy nastroju „wciągnięcie” remis wygrywa dłuższa gra zamiast kolejności alfabetycznej («The Witcher 3: Wild Hunt» przy długiej grze fabularnej). (4) Gdy przy danych warunkach pasuje tylko jedna gra wybranego rodzaju, chatbot to mówi (`T["jeden_gatunek"]`). (5) Inne gry z nowych serii („The Room Three”, „Dying Light: The Beast”, „Need for Speed Heat”) nie są brane za gry z bazy, tylko wskazywane jako podobne (`SERIE`).
- **Alternatywy:** zostać przy 94 grach (luki w rodzajach); automatyczne pobieranie danych (US_026, sprint 6).
- **Konsekwencje:** w 5 testach automatycznych oczekiwane tytuły zastąpiło sprawdzenie cech (rodzaj, długość sesji, skupienie), bo przy większym katalogu kilka gier spełnia warunki równie dobrze; tytuły z uwag prowadzącej («Mini Metro», «Celeste», «Cuphead», «The Witcher 3: Wild Hunt») zostały sprawdzane wprost. „Wieczór po pracy” w kodzie: 50/50. Prompt rozpoznawania gry po opisie zawiera listę tytułów: ok. 1,1 tys. tokenów. Wyniki z prawdziwym modelem dotyczą starszego katalogu.
