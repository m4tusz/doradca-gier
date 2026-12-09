# Testy z użytkownikami (US_004, US_005, weryfikacja persony)

Plan sesji testowych z prawdziwymi ludźmi. Wyniki wpisujemy tylko z prawdziwych rozmów, a liczymy je skryptem `testy/ocena_z_ludzmi.py`.
Plan przygotowano z pomocą asystenta AI (Claude).

## 1. Co mierzymy

| Wymaganie | Reguła z PRD | Kto ocenia |
|---|---|---|
| US_004 | co najmniej 40 z 50 rozmów ze scenariusza „wieczór po pracy” dostaje od testera ocenę trafności 4 lub 5 (skala 1–5); co najmniej 3 testerów to osoby pracujące na etat | tester, zaraz po rozmowie |
| US_005 | w co najmniej 45 z 50 propozycji uzasadnienie odwołuje się do co najmniej jednej informacji od użytkownika | dwóch członków zespołu, niezależnie |
| Persona (PRD 2.1, 2.3, 4; PO-005) | czy problem i obecne rozwiązania wyglądają tak, jak opisaliśmy | zespół, na podstawie krótkiej rozmowy |

## 2. Kto testuje

- Co najmniej 3 osoby spoza zespołu, które pracują na etat (warunek US_004). Najlepiej osoby, które grają wieczorem po pracy albo zajęciach.
- 50 rozmów łącznie, np. 5 testerów po 10 rozmów. Jedna rozmowa to jedna sytuacja: inny czas, inne zmęczenie, inna platforma.
- Członkowie zespołu nie są testerami w US_004.

## 3. Przebieg jednej sesji (ok. 30 minut na testera)

1. Powiedz testerowi:
   - że to test chatbota, a nie testera;
   - że rozmowy zapisują się w logach bez e-maili i numerów, usuwane po 30 dniach;
   - żeby nie podawał imienia, adresu ani innych danych osobowych.
   Zapytaj o zgodę. W arkuszu tester ma tylko oznaczenie (T1, T2…), bez imienia.
2. Tester używa aplikacji z kluczem zespołu, wpisanym przez członka zespołu na jego komputerze. Kluczem nie dzielimy się z testerem.
3. Dla każdej rozmowy tester:
   - opisuje własnymi słowami sytuację „wieczór po pracy”: ile ma czasu, jak bardzo jest zmęczony, na czym gra, ewentualnie na co ma ochotę i jakie gry już ma;
   - czyta propozycje i może je poprawiać tak, jak w zwykłej rozmowie;
   - na koniec ocenia trafność propozycji w skali 1–5: „Na ile te gry pasują do Twojego wieczoru?” (1 = wcale, 5 = idealnie). Może użyć gwiazdek w aplikacji, ale ocenę zawsze przepisujemy do arkusza.
4. Członek zespołu wpisuje do arkusza:
   - wiadomość testera, przepisaną albo skopiowaną;
   - tytuły propozycji;
   - uzasadnienia z odpowiedzi chatbota;
   - ocenę testera.
5. Po sesji krótka rozmowa o problemie (punkt 5).

Zapisujemy też datę i wersję aplikacji (np. `v1.0`), bo odpowiedzi modelu zależą od wersji promptu i kodu.

## 4. Arkusz i liczenie wyników

- Wzór arkusza: `testy/arkusz_testow_z_ludzmi.csv`. Separator `;`, otwiera się w Excelu i LibreOffice. Jeden wiersz to jedna propozycja gry: rozmowa z trzema propozycjami zajmuje trzy wiersze z tym samym numerem rozmowy, a ocenę testera wpisujemy przy każdym z nich.
- Kolumny `uzasadnienie_A` i `uzasadnienie_B` wypełniają dwaj członkowie zespołu osobno, bez patrzenia na siebie. Wpisują `tak`, jeśli uzasadnienie odwołuje się do czegoś, co napisał tester (czas, zmęczenie, platforma, nastrój, gry, które ma albo lubi), w przeciwnym razie `nie`. Gdy ocenią inaczej, ustalają wspólnie wynik i wpisują go w kolumnie `uzasadnienie_wspolne`.
- Wynik: `python testy/ocena_z_ludzmi.py testy/arkusz_testow_z_ludzmi.csv`. Skrypt sprawdza warunki z PRD i wypisuje wynik do `docs/METRYKI.md`.

## 5. Krótka rozmowa o problemie (weryfikacja persony, ok. 5 minut)

Notujemy odpowiedzi w punktach, bez danych osobowych:

1. Ile mniej więcej trwa u Ciebie wybór gry, zanim zaczniesz grać wieczorem?
2. Jak to zwykle robisz (biblioteka, sklep, recenzje, znajomi, coś innego)?
3. Ile masz gier, w które jeszcze nie grałeś albo nie grałaś? Ile z nich kupionych na promocji?
4. Co Cię najbardziej irytuje przy wyborze gry po pracy?
5. Czy po tej rozmowie z chatbotem użył(a)byś go w zwykły wieczór? Dlaczego?

Wnioski zapisujemy w PRD (sekcje 2.1, 2.3, 4) z liczbą rozmówców i datą. Pytanie otwarte PO-005 zamykamy po co najmniej 3 rozmowach.
