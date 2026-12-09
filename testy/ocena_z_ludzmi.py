"""Wynik testów z ludźmi (US_004, US_005) z arkusza CSV (wzór: testy/arkusz_testow_z_ludzmi.csv, opis: docs/TESTY_Z_UZYTKOWNIKAMI.md).

    python testy/ocena_z_ludzmi.py testy/arkusz_testow_z_ludzmi.csv

Jeden wiersz to jedna propozycja gry. Rozmowę wyznacza para (tester, rozmowa).
- US_004: co najmniej 40 z 50 rozmów z oceną testera 4 lub 5; co najmniej 3 testerów pracuje na etat.
- US_005: co najmniej 45 z 50 propozycji z uzasadnieniem, które odwołuje się do informacji od użytkownika
  (kolumna uzasadnienie_wspolne, a gdy pusta i oceniający się zgadzają: ich wspólna ocena).
Skrypt tylko liczy: wszystkie wartości w arkuszu muszą pochodzić z prawdziwych rozmów i prawdziwych ocen.
"""
import csv
import sys
from pathlib import Path

TAK = {"tak", "t", "1", "yes", "y"}
NIE = {"nie", "n", "0", "no"}


def wczytaj(plik):
    with open(plik, encoding="utf-8-sig", newline="") as f:
        return [w for w in csv.DictReader(f, delimiter=";") if any((v or "").strip() for v in w.values())]


def tak_nie(v):
    v = (v or "").strip().lower()
    return True if v in TAK else False if v in NIE else None


def policz(wiersze):
    rozmowy, testerzy_etat, propozycje = {}, set(), []
    braki, rozbieznosci = [], 0
    for i, w in enumerate(wiersze, start=2):
        klucz = (w["tester"].strip(), w["rozmowa"].strip())
        ocena = (w.get("ocena_testera_1_5") or "").strip()
        if ocena:
            if not ocena.isdigit() or not 1 <= int(ocena) <= 5:
                braki.append(f"wiersz {i}: ocena „{ocena}” spoza skali 1–5")
            else:
                stara = rozmowy.get(klucz)
                if stara is not None and stara != int(ocena):
                    braki.append(f"wiersz {i}: inna ocena tej samej rozmowy ({stara} i {ocena})")
                rozmowy[klucz] = int(ocena)
        else:
            rozmowy.setdefault(klucz, None)
        if tak_nie(w.get("pracuje_na_etat")):
            testerzy_etat.add(klucz[0])
        if (w.get("propozycja") or "").strip():
            a, b, wsp = tak_nie(w.get("uzasadnienie_A")), tak_nie(w.get("uzasadnienie_B")), tak_nie(w.get("uzasadnienie_wspolne"))
            if a is not None and b is not None and a != b:
                rozbieznosci += 1
                if wsp is None:
                    braki.append(f"wiersz {i}: oceniający różnią się, brak uzasadnienie_wspolne")
            wynik = wsp if wsp is not None else (a if a is not None and a == b else None)
            if wynik is None and not (a is not None and b is not None and a != b):
                braki.append(f"wiersz {i}: brak oceny uzasadnienia (A i B)")
            propozycje.append(wynik)
    ocenione = [o for o in rozmowy.values() if o is not None]
    return {
        "rozmowy": len(rozmowy), "rozmowy_z_ocena": len(ocenione), "oceny_4_5": sum(o >= 4 for o in ocenione),
        "testerzy": len({k[0] for k in rozmowy}), "testerzy_na_etat": len(testerzy_etat),
        "propozycje": len(propozycje), "uzasadnienia_tak": sum(p is True for p in propozycje),
        "uzasadnienia_ocenione": sum(p is not None for p in propozycje), "rozbieznosci_AB": rozbieznosci, "braki": braki,
    }


def main():
    plik = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).with_name("arkusz_testow_z_ludzmi.csv"))
    w = policz(wczytaj(plik))
    if not w["rozmowy"]:
        print("Arkusz jest pusty: najpierw przeprowadźcie rozmowy z testerami (docs/TESTY_Z_UZYTKOWNIKAMI.md).")
        return 1
    us004 = w["rozmowy_z_ocena"] >= 50 and w["oceny_4_5"] >= 40 and w["testerzy_na_etat"] >= 3
    us005 = w["uzasadnienia_ocenione"] >= 50 and w["uzasadnienia_tak"] >= 45
    print(f"US_004: {w['oceny_4_5']}/{w['rozmowy_z_ocena']} rozmów z oceną 4–5 (próg: ≥ 40 z 50); "
          f"testerzy: {w['testerzy']}, w tym na etat: {w['testerzy_na_etat']} (próg ≥ 3) → {'SPEŁNIONE' if us004 else 'NIESPEŁNIONE'}")
    if w["rozmowy"] > w["rozmowy_z_ocena"]:
        print(f"        rozmowy bez oceny: {w['rozmowy'] - w['rozmowy_z_ocena']} (liczone osobno, nie jako negatywne)")
    print(f"US_005: {w['uzasadnienia_tak']}/{w['uzasadnienia_ocenione']} uzasadnień odwołuje się do informacji od użytkownika "
          f"(próg: ≥ 45 z 50) → {'SPEŁNIONE' if us005 else 'NIESPEŁNIONE'}; rozbieżności oceniających: {w['rozbieznosci_AB']}")
    for b in w["braki"]:
        print("  uwaga:", b)
    return 0


if __name__ == "__main__":
    sys.exit(main())
