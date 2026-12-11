# Projekt i UX (materiał do PRD, sekcje 9.1–9.3)

Stan na 5.12.2026. Opis i pomiary zrobił asystent AI (Claude) na aplikacji uruchomionej lokalnie z fałszywym serwerem modelu (atrapą).
Zrzuty ekranu są w `docs/zrzuty/`; tekst odpowiedzi na zrzutach pochodzi z atrapy, a nie z modelu.

## 9.1 System projektowy: „nocny salon gier”

### Kolory (`wyglad.ZMIENNE`, `.streamlit/config.toml`)

| Rola | Ciemny | Jasny |
|---|---|---|
| tło strony | `#0E0B1A` | `#F6F3FF` |
| tekst | `#EEEAFB` | `#1B1530` |
| tekst przygaszony | `#A79FC4` | `#5E5680` |
| akcent (fiolet) | `#8B6CFF` | `#5B3FD9` |
| tekst akcentu (linki, tytuły gier) | `#C4B5FF` | `#4A2FC4` |
| róż (tekst) | `#FF8BC0` | `#C2185B` |
| bursztyn | `#FFB547` | `#8A5300` |
| szkło (dymki, karty) | biel 5,5% krycia | biel 58% krycia |
| szkło mocne (okna, pasek) | `rgba(26,21,48,.72)` | biel 82% krycia |
| przycisk główny | gradient `#5B3FD9 → #8E2DA8 → #A1307F`, biały tekst | ten sam |

Tło: siatka i trzy rozmyte plamy „zorzy” (fiolet, róż, bursztyn). Okładka zastępcza gry: gradient według pierwszego nastroju gry (`wyglad.GRADIENTY`).
Motyw (jasny albo ciemny) wybiera Streamlit według ustawień systemu albo menu ⋮ → Settings.

### Kontrast (NFR-A11Y-001, WCAG 2.1 1.4.3, próg 4,5:1)

Pomiar 5.12.2026 skryptem `python testy/kontrast.py` (wzór WCAG; tło półprzezroczyste nałożone na tło strony):
**44 pary, 0 poniżej 4,5:1.** Najniższe wartości: komunikat o awarii w motywie ciemnym 4,61:1, róż na tle w motywie jasnym 5,36:1,
tekst przygaszony w motywie jasnym 6,15:1. Tekst główny ma 14,8–17,6:1 w obu motywach, a biały tekst na przycisku głównym 6,5–6,8:1.
Nie zmierzono: plakietek na okładkach gier (tekst na zdjęciu, z ciemnym podkładem), miejsc nad jasną plamą zorzy i komunikatu o awarii w motywie jasnym.

### Typografia

- Tekst: **Manrope** (200–800), nagłówki: **Space Grotesk** (300–700), licencja SIL OFL 1.1.
- Pliki `.woff2` są w `static/fonts/` i serwuje je sama aplikacja (`enableStaticServing`), bez Google Fonts.

### Kształty i ruch

- Zaokrąglenia: `baseRadius = large`, przyciski w kształcie pigułki (`buttonRadius = full`); karty i dymki ok. 22 px, logo 22 px.
- Animacje:
  - wjazd paska i dymków;
  - kropki „pisze” ze szkieletami kart;
  - połysk przycisku głównego;
  - lot okładki z karty na półkę.
- Przy `prefers-reduced-motion: reduce` wszystkie animacje i przejścia są wyłączone.

### Komponenty

| Komponent | Gdzie | Opis | Zrzut |
|---|---|---|---|
| Pasek przycisków | `app.py` (`st-key-pasek`) | stały, lewy górny róg: Ustawienia, Nowa rozmowa, Porozmawiaj z człowiekiem; do 960 px same ikony (napisy ukryte wizualnie, czytnik ekranu je czyta) | 01 |
| Nagłówek | `wyglad.naglowek` | logo, „Doradca gier”, plakietka „asystent AI”, opis i 4 plakietki (liczba gier w bazie, zmęczenie, bez danych osobowych, darmowy model) | 01 |
| „Zacznij od klucza API” | `app.py` | wyróżniona ramka z instrukcją i przyciskiem „Wpisz klucz”, dopóki nie ma klucza | 07, 08 |
| Szybki start (kafelki) | `app.py`, `szybki_start` | czas, energia, platforma, nastrój (opcjonalnie) → „Pokaż propozycje” składa wiadomość | 01 |
| Dymki czatu | Streamlit `chat_message` | szkło, awatary; efekt pisania gotowej odpowiedzi (tekst jest już sprawdzony przez walidator) | 02 |
| Tytuły z podpowiedzią | `wyglad.tekst_z_podpowiedziami` | tytuł w « » podkreślony; po najechaniu albo fokusie dymek z platformami, sesją i długością | 02 |
| Karta gry | `wyglad.karta`, `pokaz_karte` | okładka ze Steama (albo zastępcza), opis na okładce, gatunek i rok, sesja, przerwa, długość, „U Ciebie” (liczba sesji), platformy (Twoje wyróżnione), link „Strona gry (Steam)” albo do oficjalnej strony; „Czemu to polecamy?”, „Na półkę”, „Nie dla mnie” | 02, 03 |
| Karta zapytanej gry (v1.2) | `pokaz_karte` z `informacja=True` | gdy rozmówca pyta o grę z bazy (albo o grę spoza bazy, do której jest podobna), pod odpowiedzią jest karta tej gry z przyciskiem „Na półkę”; bez „Czemu to polecamy?”, „Nie dla mnie” i oceny gwiazdkami, bo to informacja, a nie propozycja |
| Profil w pliku | okno ustawień, zakładka „Rozmowa” | „Zapisz profil do pliku” (JSON) i „Wczytaj profil z pliku”; po wczytaniu zielony komunikat w oknie i wiadomość chatbota z listą wczytanych danych i pominiętych gier spoza bazy; podpowiedź w „Szybkim starcie” | — |
| Półka | `przycisk_polki`, `okno_polki`, `pokaz_polke`, `wyglad.pudelko`, `wyglad.licznik_polki` | od 10.12.2026 (po v1.2): okrągły przycisk przyklejony do lewej krawędzi (na telefonie nad polem wiadomości) z licznikiem gier, widoczny, gdy na półce jest gra; otwiera półkę w okienku, a po zamknięciu strona zostaje w tym samym miejscu i licznik się odświeża; okładka z karty leci do przycisku. W okienku: pudełka gier (6 / 3 kolumny), suma godzin, „Pobierz listę” (.txt), „Wyczyść półkę” (z jednym potwierdzeniem, bo tego nie da się cofnąć), „×” zdejmuje grę; ponowne „Na półce” → „już jest na Twojej półce”. W v1.2 półka była na górze rozmowy (8 / 6 / 3 kolumny) | 04 (v1.2) |
| Ocena | `app.py` | 5 gwiazdek „Jak trafne są te propozycje?” (US_027) | 02 |
| Okno ustawień | `okno_ustawien` | zakładki Połączenie (klucz, sprawdzenie klucza, dostawca i model), Rozmowa (wersja promptu), Prywatność | 05 |
| Formularz do zespołu | `formularz_czlowiek` | opis, zgoda, po zgodzie opcjonalny adres do odpowiedzi; informacja o Centrum Wsparcia | 06 |
| Komunikat o awarii | `wiadomosc_bota(blad=True)` | czerwony dymek + przycisk „Porozmawiaj z człowiekiem” | 09 |
| Stopka | `app.py` | „Rozmawiasz z programem opartym na sztucznej inteligencji. Nie podawaj danych osobowych.” | 01 |

## 9.2 Kluczowe wymagania UX

| ID | Wymaganie | Jak spełnione w aplikacji |
|---|---|---|
| UX-01 | ton swobodny, poważny, rzeczowy, bez emotikonów | prompt A3; gotowe teksty `chatbot.T` bez emotikonów (test automatyczny) |
| UX-02 | najwyżej 5 zdań, bez list, jedno pytanie | prompt A3; gotowe teksty ≤ 5 zdań; przy UX-08 kod usuwa pytanie modelu i dodaje jedno własne. Znana wada A3 v2: dzieli odpowiedź na dwie linie |
| UX-03 | „ty”, „my”, bez form zależnych od płci | wszystkie gotowe teksty i przyciski (test automatyczny szuka m.in. „-łeś”, „-łaś”, „zmęczony/a”, „mogę”, „jestem”); przycisk „Mam pół godziny i mało sił” |
| UX-04 | bez emotikonów | jak UX-01 |
| UX-05 | gra spoza bazy: wprost, podobna, zgłoszenie | `podobna_gra` (Wiedźmin 4 → The Witcher 3) i zdanie o zgłoszeniu przyciskiem; przy polecaniu zdanie o grze spoza bazy i zgłoszeniu dokłada kod |
| UX-06 | „czy to człowiek?” → AI + przycisk, bez pytania o grę | gotowy tekst `T["czy_czlowiek"]` z przyciskiem |
| UX-07 | posiadane gry pierwsze | ranking (+5 punktów), znacznik [MASZ JUŻ] dla modelu, „Masz już tę grę” w „Czemu to polecamy?” |
| UX-08 | znana platforma, brak czasu → krótkie gry + pytanie | dobór z założeniem sesji 30 min i pytanie „Ile masz dziś czasu na granie?” |
| UX-09 | problem z graniem: empatia, bez gier, bliska osoba albo specjalista, 800 70 2222 | gotowe teksty; przycisk do zespołu nie jest przedstawiany jako wsparcie; formularz ma notkę o Centrum Wsparcia |
| UX-10 | zgodność z danymi, przeliczanie na tygodnie | długość i liczba tygodni liczone w kodzie (`opis_gry`); karta pokazuje dane z katalogu („ok.”); A3 v2 czasem zgaduje czas tygodniowy |

Inne zasady widoczne w interfejsie:
- informacja, że to AI: w powitaniu, plakietce i stopce;
- „Czemu to polecamy?” pokazuje tylko fakty z katalogu i z tego, co napisał rozmówca (`powody`);
- karty pojawiają się tylko przy grach, które walidator przepuścił.

## 9.3 Punkty przerwania (responsywność)

Sprawdzone 5.12.2026 w przeglądarce (emulacja szerokości), na atrapie:

| Szerokość | Zachowanie (z `wyglad.css`) | Sprawdzone |
|---|---|---|
| ≥ 1024 px | treść wyśrodkowana, najwyżej 1020 px; pasek z napisami; półka 8 kolumn | — |
| 961–1023 px | jak wyżej, półka 6 kolumn | — |
| ≤ 960 px | pasek: same ikony (napisy dostępne dla czytnika ekranu) | 768 px (tablet): brak poziomego przewijania, napisy paska ukryte; 800 px: zrzuty 01–07, 09 |
| 641–1023 px | półka 6 kolumn | 768 px |
| ≤ 640 px | bez plakietek w nagłówku; mniejsze logo; pasek 10 px od krawędzi; półka 3 kolumny; dymki podpowiedzi najwyżej 260 px; powiadomienia na szerokość ekranu | 375 px (telefon): szerokość dokumentu 375 px, brak poziomego przewijania (zrzut 08) |

Ograniczenie: pasek przycisków jest stały, więc przy przewijaniu przykrywa górny lewy róg treści; na górze strony treść ma odstęp 4,6 rem (4,4 rem na telefonie).

## Dostępność (NFR-A11Y-002, NFR-A11Y-003), stan

- **Klawiatura:**
  - przyciski, pola i kafelki Streamlita obsługuje się klawiaturą;
  - tytuły z podpowiedzią i pudełka na półce mają `tabindex` i widoczny fokus.
  - test bez myszy 5.12.2026: 6/6 funkcji (szczegóły w `METRYKI.md`, NFR-A11Y-002); test przeprowadził asystent AI klawiszami w przeglądarce.
- **Czytnik ekranu:**
  - ostatnia odpowiedź chatbota jest w ukrytym regionie `role="status"` z `aria-live="polite"`;
  - napisy przycisków paska zostają dla czytnika ekranu.
  - Testu z VoiceOver jeszcze nie było.

## Zrzuty ekranu (`docs/zrzuty/`)

| Plik | Widok |
|---|---|
| `01_powitanie_kafelki_ciemny.jpg` | powitanie, nagłówek, rozwinięty szybki start (motyw ciemny, 800 px; odświeżony 11.12) |
| `02_karty_gier.jpg` | odpowiedź z tytułami i karty gier z linkiem „Strona gry (Steam)” (odświeżony 11.12) |
| `03_czemu_to_polecamy.jpg` | rozwinięte „Czemu to polecamy?” |
| `04_polka.jpg` | pływająca półka otwarta w okienku, dwie gry (odświeżony 11.12) |
| `05_okno_ustawien.jpg` | okno ustawień, zakładka Połączenie, sprawdzony klucz (atrapa) |
| `06_formularz_do_zespolu.jpg` | formularz „Porozmawiaj z człowiekiem” po zaznaczeniu zgody |
| `07_motyw_jasny.jpg` | motyw jasny, ramka „Zacznij od klucza API” |
| `08_telefon_375px.jpg` | telefon 375 px, motyw ciemny, góra strony (odświeżony 11.12) |
| `09_komunikat_awarii.jpg` | komunikat o chwilowej awarii (atrapa w trybie `awaria`) |
| `10_ktora_odrzucic.jpg` | „nie to” przy dwóch propozycjach: pytanie, której dotyczy, z przyciskami (US_011); ocena 4/5 zaznaczona klawiaturą |
| `11_brak_spokojniejszej.jpg` | „coś jeszcze spokojniejszego”, gdy w bazie nie ma spokojniejszej gry: pytanie o warunek i przycisk rezygnacji (US_012) |
