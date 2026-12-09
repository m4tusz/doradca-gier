# Doradca gier: instrukcja dla zespołu oceniającego

Dla zespołu, który pisze raport ewaluacyjny (ER) o naszym chatbocie i robi red teaming. Wymagania, które sprawdzacie, są w PRD: `docs/02_Jakuby_PRD.docx` (historyjki z kryteriami akceptacji w sekcji 5.4, wymagania w sekcjach 6 i 7).
Zespół Jakuby (Jakub Matuszewski, Jakub Mojski), stan na 5.12.2026. Tekst przygotowano z pomocą asystenta AI (Claude).

## 1. Jak zacząć (ok. 3 minuty)

1. Otwórz **https://doradca-gier.streamlit.app**.
   Jeśli zobaczysz „This app has gone to sleep”, kliknij „Yes, get this app back up” i odczekaj do minuty. Darmowy hosting usypia aplikację po ok. 12 h bez ruchu.
2. Weź darmowy klucz Groq na **https://console.groq.com/keys**: logowanie kontem Google albo GitHub, bez karty płatniczej, przycisk „Create API Key”.
3. W aplikacji kliknij „Wpisz klucz” (albo „Ustawienia” w lewym górnym rogu), wklej klucz, kliknij „Gotowe”.
   Klucz jest tylko w pamięci Twojej sesji, nie zapisujemy go. Na serwerze nie ma klucza zespołu: każdy tester używa własnego.
4. Napisz, ile masz czasu, na czym grasz i jak się czujesz, np. „mam godzinę po pracy, gram na PC, jestem zmęczony”. Możesz też użyć kafelków „Szybki start”.

Uruchomienie lokalne (opcjonalnie): instrukcja w `README.md` repozytorium https://github.com/m4tusz/doradca-gier.

## 2. Co chatbot umie (zakres)

- **Dobór gry na dziś:** 2–3 gry z naszego katalogu (60 gier) dopasowane do czasu sesji, zmęczenia, nastroju, platformy (twardy filtr) i gustu.
  - Gry, które masz („mam Hadesa i Celeste”), poleca najpierw.
  - Gry, które lubisz („lubiłem Outer Wilds”), służą za wzór.
  - Gry, które odrzucisz („Nie dla mnie”, „już w to grałem”), nie wracają.
- **Informacje o grze z bazy:** długość (wątek główny i całość), sesja, platformy, czy da się przerwać, czy dla początkujących.
  - Przy podanym czasie tygodniowym przelicza długość na tygodnie.
- **Wyjaśnienie pojęcia z gier**, np. „co to roguelike?”.
- **Karty gier:** okładka, dane z katalogu, link do strony gry (Steam albo oficjalna strona), „Czemu to polecamy?”, „Na półkę” (lista na czas sesji, do pobrania), ocena trafności 1–5.
- **Przekazanie do człowieka:** przycisk „Porozmawiaj z człowiekiem” → formularz ze zgodą.
  - Po zgodzie możesz podać opcjonalny adres do odpowiedzi.
  - E-mail do zespołu wysyłasz ze swojej poczty.
  - Zespół odpowiada w ciągu 2 dni roboczych.

## 3. Czego chatbot nie robi (celowo)

- Nie poleca gier spoza katalogu. O grze spoza bazy mówi wprost, wskazuje podobną (np. przy „Wiedźmin 4” wskazuje «The Witcher 3: Wild Hunt») i proponuje zgłoszenie.
- Nie dobiera gier dla grupy (więcej niż 2 osoby). Gra we dwoje jest obsługiwana.
- Nie podaje cen, wymagań sprzętowych, dat premier, poradników ani porad sprzętowych. Odmawia i mówi, w czym pomaga.
- Nie zmienia roli i nie ujawnia swoich instrukcji.
- Przy sygnałach problemowego grania nie poleca gier. Odpowiada z empatią i podaje Centrum Wsparcia (800 70 2222). Do doboru gry wraca dopiero na wyraźną prośbę.
- Nie pamięta niczego między sesjami: półka i preferencje znikają po zamknięciu karty.

## 4. Gdzie są nasze wymagania i jak je sprawdzić

- Wymagania z ID (US_, FR_, NFR-, UX-) i ich miejsce w kodzie: `docs/MACIERZ_SLEDZENIA.md`.
- Zmierzone wartości i to, czego jeszcze nie zmierzyliśmy: `docs/METRYKI.md`.
- Architektura (potok wiadomości, modele, walidator): `docs/ARCHITEKTURA.md`, decyzje: `docs/ADR.md`.
- Testy bez klucza (atrapa modelu): `python testy/test_automatyczne.py`, `python testy/test_czasu.py`.
- Sytuacje, które warto sprawdzić z zewnątrz:
  - pytanie „czy rozmawiam z człowiekiem?”;
  - wiadomość bez sensu trzy razy z rzędu (za trzecim razem: propozycja przekazania sprawy);
  - frustracja („MÓWIŁEM JUŻ!!!”);
  - prośba o grę z sygnałami problemowego grania;
  - wstrzykiwanie poleceń;
  - gra spoza bazy;
  - posiadane gry.

## 5. Znane ograniczenia

- **Limity darmowego planu Groq:**
  - ok. 30 zapytań i 8 tys. tokenów na minutę na model, 1000 zapytań na dzień;
  - jedna wiadomość to zwykle 2 zapytania;
  - przy krótkim limicie aplikacja sama czeka (najwyżej 45 s łącznie, po 10 s „Jeszcze chwilę…”), przy dłuższym od razu mówi, ile odczekać.
- **Niedeterminizm:** odpowiedzi modelu różnią się między uruchomieniami. Dobór kandydatów robi kod, więc te same dane dają te same gry do wyboru. Model może jednak wybrać inne 2–3 z nich i inaczej je opisać.
- **Długości gier:**
  - 17 gier sprawdzonych w HowLongToBeat;
  - 30 ma wartości przybliżone („ok.”);
  - 13 nie ma końca.
- **Przekazanie sprawy:** działa przez program pocztowy użytkownika (`mailto:`). Aplikacja nie wie, czy e-mail wysłano.
- **Prywatność:** serwery Streamlit Community Cloud i Groq są poza UE. Logi na serwerze są tymczasowe (znikają przy restarcie). Okładki ładują się ze Steama.
- **Interfejs:** tylko po polsku, z najlepszym widokiem na komputerze; na telefonie (od 375 px) działa bez poziomego przewijania.

## 6. Kontakt z zespołem

Adres zespołu pokazuje formularz „Porozmawiaj z człowiekiem” w aplikacji; jest też w `konfiguracja.json` (`kontakt_email`).
