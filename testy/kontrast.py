"""Pomiar kontrastu kolorów tekstu z tłem (NFR-A11Y-001, WCAG 2.1 1.4.3: co najmniej 4,5:1).

    python testy/kontrast.py

Liczy współczynnik kontrastu według wzoru WCAG dla par kolor tekstu / tło z wyglad.ZMIENNE (oba motywy).
Tło półprzezroczyste (szkło) jest nakładane na jednolite tło strony; zorza w tle (gradienty) nie jest liczona,
więc wynik dotyczy miejsc bez zorzy. Plakietki na okładkach gier (tekst na zdjęciu) trzeba ocenić osobno.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import wyglad  # noqa: E402

PROG = 4.5


def rgba(kolor):
    if kolor.startswith("#"):
        h = kolor[1:]
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (1.0,)
    r, g, b, a = re.findall(r"[\d.]+", kolor)
    return int(r), int(g), int(b), float(a)


def naloz(gora, dol):
    """Kolor półprzezroczysty `gora` na jednolitym `dol`."""
    r, g, b, a = rgba(gora)
    r2, g2, b2, _ = rgba(dol)
    return tuple(round(a * x + (1 - a) * y) for x, y in ((r, r2), (g, g2), (b, b2)))


def luminancja(rgb):
    def kanal(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (kanal(c) for c in rgb[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def kontrast(a, b):
    la, lb = sorted((luminancja(a), luminancja(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def pary(tryb):
    z = wyglad.ZMIENNE[tryb]
    tla = {"tło strony": rgba(z["tlo"])[:3], "szkło (dymki, karty)": naloz(z["szklo"], z["tlo"]),
           "szkło mocne (okna, pasek)": naloz(z["szklo-mocne"], z["tlo"]),
           "dymek podpowiedzi": naloz(z["szklo-dymek"], z["tlo"])}
    teksty = {k: rgba(z[k])[:3] for k in ("tekst", "przygaszony", "akcent-tekst", "roz-tekst", "bursztyn")}
    for nt, t in teksty.items():
        for ntl, tl in tla.items():
            yield tryb, nt, ntl, kontrast(t, tl)


def main():
    wyniki = list(pary("dark")) + list(pary("light"))
    # przycisk główny: biały tekst na gradiencie (#5B3FD9 → #8E2DA8 → #A1307F), oba motywy
    for kolor in ("#5B3FD9", "#8E2DA8", "#A1307F"):
        wyniki.append(("oba", "biały na przycisku głównym", kolor, kontrast((255, 255, 255), rgba(kolor)[:3])))
    # komunikat o awarii (st.error Streamlita): kolory odczytane w przeglądarce 5.12.2026, motyw ciemny,
    # tło rgba(255,108,108,.2) na dymku czatu (szkło na tle strony)
    tlo_dymka = naloz(wyglad.ZMIENNE["dark"]["szklo"], wyglad.ZMIENNE["dark"]["tlo"])
    tlo_bledu = naloz("rgba(255,108,108,.2)", "#%02x%02x%02x" % tlo_dymka)
    wyniki.append(("dark", "komunikat o awarii", "tło komunikatu o awarii", kontrast((255, 108, 108), tlo_bledu)))
    print(f"{'motyw':6} {'tekst':28} {'tło':28} kontrast")
    zle = 0
    for tryb, nt, ntl, k in wyniki:
        ok = k >= PROG
        zle += not ok
        print(f"{tryb:6} {nt:28} {ntl:28} {k:5.2f}:1 {'OK' if ok else 'PONIŻEJ 4,5'}")
    print(f"\nPar: {len(wyniki)}, poniżej {PROG}:1: {zle}")
    return zle


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
