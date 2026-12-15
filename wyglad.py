"""Wygląd Doradcy gier: zmienne kolorów, nagłówek, karty gier, okładki, podpowiedzi przy tytułach i animacja „pisze”.

Tylko budowanie HTML i CSS (bez logiki chatbota). Każdy tekst z modelu albo od użytkownika jest najpierw
zabezpieczany przez html.escape, a dopiero potem dostaje nasze znaczniki, więc model nie może wstrzyknąć HTML.
Okładki gier pochodzą ze sklepu Steam (dane/obrazki.json, skrypt testy/obrazki_steam.py) i ładują się w przeglądarce
z serwerów Steam. Gry spoza Steama dostają okładkę zastępczą z gradientem.
"""
import base64
import html
import json
import re
from pathlib import Path

import chatbot

KATALOG = Path(__file__).parent
OBRAZKI = json.loads((KATALOG / "dane" / "obrazki.json").read_text(encoding="utf-8"))["gry"]

ZMIENNE = {
    "dark": {
        "tlo": "#0E0B1A", "zorza1": "rgba(109,74,255,.38)", "zorza2": "rgba(255,95,168,.24)", "zorza3": "rgba(255,181,71,.13)",
        "siatka": "rgba(255,255,255,.028)", "szklo": "rgba(255,255,255,.055)", "szklo-mocne": "rgba(26,21,48,.72)",
        "szklo-dymek": "rgba(24,19,44,.94)", "ramka": "rgba(255,255,255,.10)", "tekst": "#EEEAFB", "przygaszony": "#A79FC4",
        "fiolet": "#8B6CFF", "roz": "#FF5FA8", "roz-tekst": "#FF8BC0", "bursztyn": "#FFB547", "akcent-tekst": "#C4B5FF",
        "cien": "rgba(0,0,0,.35)", "poswiata": "rgba(109,74,255,.35)", "zaznaczenie": "rgba(139,108,255,.22)",
        "szkielet1": "rgba(255,255,255,.05)", "szkielet2": "rgba(255,255,255,.13)",
    },
    "light": {
        "tlo": "#F6F3FF", "zorza1": "rgba(109,74,255,.22)", "zorza2": "rgba(255,95,168,.16)", "zorza3": "rgba(255,181,71,.18)",
        "siatka": "rgba(27,21,48,.035)", "szklo": "rgba(255,255,255,.58)", "szklo-mocne": "rgba(255,255,255,.82)",
        "szklo-dymek": "rgba(255,255,255,.96)", "ramka": "rgba(91,63,217,.16)", "tekst": "#1B1530", "przygaszony": "#5E5680",
        "fiolet": "#5B3FD9", "roz": "#C2185B", "roz-tekst": "#C2185B", "bursztyn": "#8A5300", "akcent-tekst": "#4A2FC4",
        "cien": "rgba(60,40,140,.12)", "poswiata": "rgba(91,63,217,.25)", "zaznaczenie": "rgba(91,63,217,.14)",
        "szkielet1": "rgba(91,63,217,.06)", "szkielet2": "rgba(91,63,217,.15)",
    },
}
# gradient okładki zastępczej i tła pod okładką według pierwszego nastroju gry
GRADIENTY = {
    "odprezenie": ("#1FA2A6", "#6D4AFF"), "wciagniecie": ("#4B2BD1", "#1B1A4A"), "wyzwanie": ("#D7263D", "#F49D37"),
    "emocje": ("#FF5FA8", "#6D4AFF"), "smiech": ("#FFB547", "#FF5FA8"), "rywalizacja": ("#00B4D8", "#3A0CA3"),
}
PLATFORMA_PL = {"Mobile": "Telefon"}

_SVG_PAD = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="1.8" '
            'stroke-linecap="round" stroke-linejoin="round"><path d="M6 11h4M8 9v4"/><path d="M15 12h.01M18 10h.01"/>'
            '<path d="M17.3 5H6.7a4 4 0 0 0-3.96 3.43l-.7 5.02A3 3 0 0 0 7.5 16.2L9 14.5h6l1.5 1.7a3 3 0 0 0 5.46-2.75'
            'l-.7-5.02A4 4 0 0 0 17.3 5z"/></svg>')
LOGO = f'<img alt="" src="data:image/svg+xml;base64,{base64.b64encode(_SVG_PAD.encode()).decode()}">'
e = html.escape


def _css():  # czytany przy każdym odświeżeniu (mały plik), więc zmiany w wyglad.css widać od razu
    return (KATALOG / "wyglad.css").read_text(encoding="utf-8")


def styl(tryb):
    """Cały CSS z kolorami dla motywu 'light' albo 'dark'."""
    zm = ZMIENNE.get(tryb, ZMIENNE["dark"])
    zmienne = ";".join(f"--dg-{k}:{v}" for k, v in zm.items())
    return f"<style>:root{{{zmienne}}}\n{_css()}</style>"


def naglowek(maly=False):
    chipy = "" if maly else (
        f'<div class="dg-chipy"><span class="dg-chip"><b>{len(chatbot.KATALOG)}</b> gier w bazie</span>'
        '<span class="dg-chip">Dopasowanie do zmęczenia</span><span class="dg-chip">Bez danych osobowych</span>'
        '<span class="dg-chip">Darmowy model AI</span></div>')
    pod = "" if maly else ('<p class="dg-pod">Powiedz, ile masz czasu, ile sił i na czym grasz. '
                           'Dobierzemy 2–3 gry z naszej bazy, a nie z całego internetu.</p>')
    return (f'<div class="dg-hero{" dg-maly" if maly else ""}"><div class="dg-logo">{LOGO}</div><div>'
            f'<h1><span class="dg-gradient">Doradca gier</span><span class="dg-odznaka"><i></i>asystent AI</span></h1>'
            f'{pod}{chipy}</div></div>')


# US_006: link do strony gry. Gry ze Steama: strona sklepu z appid; pozostałe: oficjalne strony (sprawdzone 5.12.2026)
STRONY_SPOZA_STEAM = {
    "G007": ("https://animalcrossing.nintendo.com/new-horizons/", "Nintendo"),
    "G039": ("https://www.minecraft.net/", "minecraft.net"),
    "G052": ("https://zelda.nintendo.com/breath-of-the-wild/", "Nintendo"),
    "G060": ("https://mariokart8.nintendo.com/", "Nintendo"),
    # dodane 11.12.2026
    "G061": ("https://worldofwarcraft.blizzard.com/pl-pl/", "Blizzard"),
    "G083": ("https://www.nintendo.com/us/store/products/super-mario-odyssey-switch/", "Nintendo"),
    "G084": ("https://www.nintendo.com/us/store/products/the-legend-of-zelda-tears-of-the-kingdom-switch/", "Nintendo"),
    "G089": ("https://www.fortnite.com/", "fortnite.com"),
    "G090": ("https://www.leagueoflegends.com/pl-pl/", "Riot Games"),
    # dodane 13.12.2026
    "G095": ("https://www.nintendo.com/us/store/products/nintendo-switch-sports-switch/", "Nintendo"),
    "G099": ("https://www.gran-turismo.com/", "gran-turismo.com"),
    "G102": ("https://www.alanwake.com/", "alanwake.com"),
    "G122": ("https://www.fallguys.com/", "fallguys.com"),
    "G124": ("https://www.nintendo.com/us/store/products/super-smash-bros-ultimate-switch/", "Nintendo"),
    "G130": ("https://playvalorant.com/", "Riot Games"),
    "G140": ("https://genshin.hoyoverse.com/", "HoYoverse"),
    "G144": ("https://www.nintendo.com/us/store/products/kirby-and-the-forgotten-land-switch/", "Nintendo"),
    "G145": ("https://www.nintendo.com/us/store/products/super-mario-bros-wonder-switch/", "Nintendo"),
    "G149": ("https://supercell.com/en/games/clashroyale/", "Supercell"),
    "G150": ("https://www.altosodyssey.com/", "altosodyssey.com"),
}


def strona_gry(g):
    """(adres, nazwa serwisu) strony gry albo None."""
    appid = OBRAZKI.get(g["id"], {}).get("steam_appid")
    if appid:
        return f"https://store.steampowered.com/app/{appid}/", "Steam"
    return STRONY_SPOZA_STEAM.get(g["id"])


def _gradient(g):
    a, b = GRADIENTY.get((g["nastroj"] or ["wciagniecie"])[0], GRADIENTY["wciagniecie"])
    return f"linear-gradient(135deg, {a}, {b})"


def tlo_okladki(g):
    """Styl tła: okładka ze Steama nad gradientem (gdy obrazek się nie załaduje, zostaje gradient)."""
    obraz = OBRAZKI.get(g["id"], {}).get("obrazek")
    warstwy = (f"url('{obraz}'), " if obraz else "") + _gradient(g)
    return f"background-image:{warstwy}"


def _zastepcza(g):
    if OBRAZKI.get(g["id"]):
        return ""
    return f'<span class="dg-zastepcza"><b>{e(g["tytul"])}</b><small>{e(g["gatunek"])}</small></span>'


def _liczba(x):
    return f"{x:g}".replace(".", ",")


def _sesje_slowo(n):
    if n == 1:
        return "sesja"
    return "sesje" if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else "sesji"


def _dlugosc(g):
    if g["bez_konca"] or not g["dlugosc_glowna_h"]:
        return "bez określonego końca"
    return f"ok. {_liczba(g['dlugosc_glowna_h'])} h"


def karta(g, k, platformy_uzytkownika):
    """Górna część karty gry (okładka, tytuł, fakty). „Czemu to polecamy?” i „Nie dla mnie” dokłada app.py."""
    plakietki = [f'<span class="dg-plakietka">{g["sesja_min"]} min sesja</span>']
    if k.get("posiadana"):
        plakietki.insert(0, '<span class="dg-plakietka dg-masz">masz już tę grę</span>')
    fakty = [("Sesja", f"ok. {g['sesja_min']} min"),
             ("Przerwa", "w każdej chwili" if g["przerwanie"] else
              "po skończonej rozgrywce" if g["bez_konca"] and "multiplayer" in g["tryb"] else "w punktach zapisu"),
             ("Długość", _dlugosc(g))]
    if k.get("tygodnie"):
        fakty.append(("U Ciebie", f"ok. {k['tygodnie']} tyg. przy {_liczba(k['tygodniowo_h'])} h/tydz."))
    elif k.get("sesje"):
        fakty.append(("U Ciebie", f"ok. {k['sesje']} {_sesje_slowo(k['sesje'])} po {k['czas_min']} min"))
    dl = "".join(f"<dt>{e(a)}</dt><dd>{e(b)}</dd>" for a, b in fakty)
    platformy = "".join(f'<span class="{"dg-twoja" if p in platformy_uzytkownika else ""}">'
                        f'{e(PLATFORMA_PL.get(p, p))}</span>' for p in g["platformy"])
    return (f'<div class="dg-karta-okladka" tabindex="0" role="img" aria-label="Okładka gry {e(g["tytul"])}. '
            f'Opis: {e(g["opis"])}" style="{tlo_okladki(g)}">{_zastepcza(g)}'
            f'<span class="dg-plakietki">{"".join(plakietki)}</span>'
            f'<span class="dg-opis-nakladka" aria-hidden="true">{e(g["opis"])}</span></div>'
            f'<div class="dg-karta-tytul">{e(g["tytul"])}</div>'
            f'<div class="dg-karta-meta">{e(g["gatunek"])} · {g["rok"]}</div>'
            f'<dl class="dg-fakty">{dl}</dl><div class="dg-platformy">{platformy}</div>{_link_strony(g)}')


def _link_strony(g):
    strona = strona_gry(g)
    if not strona:
        return ""
    adres, serwis = strona
    return (f'<a class="dg-strona" href="{e(adres)}" target="_blank" rel="noopener noreferrer" '
            f'aria-label="Strona gry {e(g["tytul"])} w serwisie {e(serwis)} (otwiera się w nowej karcie)">'
            f'Strona gry ({e(serwis)}) ↗</a>')


def _dymek(g):
    opis = g["opis"].split(". ")[0].rstrip(".") + "."
    meta = f"{g['gatunek']} · {g['rok']} · sesja ok. {g['sesja_min']} min · {_dlugosc(g)}"
    plat = ", ".join(PLATFORMA_PL.get(p, p) for p in g["platformy"])
    return (f'<span class="dg-dymek" role="tooltip"><span class="dg-dymek-okladka" style="{tlo_okladki(g)}"></span>'
            f'<span class="dg-dymek-tresc"><span class="dg-dymek-tytul">{e(g["tytul"])}</span>'
            f'<span class="dg-dymek-meta">{e(meta)}</span><span>Platformy: {e(plat)}</span>'
            f'<span class="dg-dymek-opis">{e(opis)}</span></span></span>')


def tekst_z_podpowiedziami(tekst):
    """Tekst odpowiedzi jako bezpieczny HTML: tytuły gier z katalogu w « » dostają podpowiedź po najechaniu."""
    bezpieczny = e(str(tekst)).replace("$", "\\$").replace("*", "\\*").replace("_", "\\_")

    def zamien(m):
        g = chatbot.znajdz_gre(html.unescape(m.group(1)))
        if not g:
            return f"<b>«{m.group(1)}»</b>"
        return f'<span class="dg-gra" tabindex="0">«{m.group(1)}»{_dymek(g)}</span>'

    return re.sub(r"«([^»]{1,80})»", zamien, bezpieczny)


def pisze(szkielety=False, dluzej=False):
    """Animacja „Doradca gier pisze…”; przy doborze gier także migoczące szkielety kart.
    dluzej=True (po 10 s czekania, US_020): napis „Jeszcze chwilę…” zamiast samych kropek."""
    karty = ""
    if szkielety:
        jedna = '<div class="dg-szkielet"><span></span><span></span><span></span><span></span></div>'
        karty = f'<div class="dg-szkielety" aria-hidden="true">{jedna * 2}</div>'
    return (f'<div class="dg-pisze" role="status"><span class="dg-kropki" aria-hidden="true"><i></i><i></i><i></i></span>'
            f'{"Jeszcze chwilę…" if dluzej else "Doradca gier pisze…"}</div>{karty}')


def naglowek_polki(liczba, slowo, godziny, bez_konca):
    """Tytuł półki z licznikiem gier i sumą godzin głównych wątków."""
    dodatek = f" + {bez_konca} bez końca" if bez_konca else ""
    return (f'<div class="dg-polka-tytul"><span class="dg-polka-ikona" aria-hidden="true"></span>'
            f'<div><h2>Twoja półka</h2><p><b>{liczba}</b> {e(slowo)} · ok. <b>{_liczba(godziny)} h</b> '
            f'głównych wątków{e(dodatek)}</p></div></div>')


def licznik_polki(liczba, nowa_gid=None):
    """Licznik gier na okrągłym przycisku półki. Gdy właśnie odłożono grę, znacznik mówi skryptowi lotu,
    dokąd ma polecieć okładka (napis dla czytnika ekranu jest na samym przycisku)."""
    nowy = f' dg-cel-nowy" data-gid="{e(nowa_gid)}' if nowa_gid else ""
    return f'<span class="dg-polka-licznik{nowy}" aria-hidden="true">{int(liczba)}</span>'


def pudelko(g, nowe=False):
    """Pudełko gry na półce. Po najechaniu, dotknięciu albo Tab pokazuje tę samą kartę co podpowiedź przy tytule."""
    return (f'<div class="dg-pudelko{" dg-nowe" if nowe else ""}" data-gid="{e(g["id"])}" tabindex="0" '
            f'aria-label="{e(g["tytul"])}: pokaż informacje o grze">'
            f'<span class="dg-pudelko-okladka" style="{tlo_okladki(g)}">{_zastepcza(g)}</span>'
            f'<span class="dg-pudelko-grzbiet" aria-hidden="true"></span>'
            f'<span class="dg-pudelko-podpis" aria-hidden="true">{e(g["tytul"])}</span>{_dymek(g)}</div>')


# Przewijanie do nowej wiadomości rozmówcy. Stały skrypt (bez danych od użytkownika i modelu).
# Gdy pojawi się nowy dymek rozmówcy (także „uzytkownik_nowa” w czasie, gdy chatbot pisze), strona przewija się tak,
# żeby ten dymek był u góry, a pod nim było widać „pisze” i odpowiedź. Dymki obecne przy wczytaniu strony nie przewijają.
# Pusta rozmowa (otwarcie strony, „Nowa rozmowa”) zostaje na górze: Streamlit „przykleja” stronę z czatem do dołu,
# przez co na telefonie nagłówek z plakietką „asystent AI” znikał poza ekranem. Pierwszy ruch użytkownika to wyłącza.
SKRYPT_PRZEWIJANIA = """<script>
(() => {
  if (window.__dgPrzewijanie) return;
  window.__dgPrzewijanie = 2;
  const widziane = new Set();
  const klucz = (el) => (el.className.match(/st-key-uzytkownik_[0-9a-z]+/) || [''])[0];
  const przewin = (el) => {
    const dymek = el.closest('[data-testid="stChatMessage"]') || el;
    const plynnie = !window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    // Streamlit sam „przykleja” czat do dołu strony, gdy dochodzą karty i okładki. Czekamy, aż wysokość strony
    // przestanie się zmieniać (najdłużej 4 s), i dopiero wtedy przewijamy, żeby było widać początek odpowiedzi.
    const kont = document.querySelector('[data-testid="stAppScrollToBottomContainer"]') || document.scrollingElement;
    // Potem przez 3 s pilnujemy miejsca: gdy Streamlit mimo to ściągnie stronę na dół, wracamy do dymka.
    let wys = -1, poz = -1, stale = 0, ile = 0, cel = false, koniec = 70;
    clearInterval(window.__dgPrzewTimer);
    window.__dgPrzewTimer = setInterval(() => {
      ile += 1;
      if (ile > koniec || !dymek.isConnected) return clearInterval(window.__dgPrzewTimer);
      stale = kont.scrollHeight === wys && (!cel || kont.scrollTop === poz) ? stale + 1 : 0;
      wys = kont.scrollHeight;
      poz = kont.scrollTop;
      if (!cel && (stale >= 3 || ile >= 40)) {
        cel = true;
        stale = 0;
        koniec = ile + 30;
        dymek.scrollIntoView({ behavior: plynnie ? 'smooth' : 'auto', block: 'start' });
      } else if (cel && stale >= 3) {
        stale = 0;
        dymek.scrollIntoView({ behavior: 'auto', block: 'start' });  // już na miejscu: nic się nie rusza
      }
    }, 100);
  };
  const DYMKI = '[class*="st-key-uzytkownik_"]';
  let goraTimer = 0;
  const zostanNaGorze = () => {
    clearInterval(goraTimer);
    let ile = 0, stale = 0, poz = -1, wys = -1, czeka = false;
    const krok = () => {
      ile += 1;
      if (document.querySelector(DYMKI)) return clearInterval(goraTimer);
      // Streamlit „odkleja” stronę od dołu dopiero po przesunięciu zrobionym, gdy jego animacja się skończy.
      // Czekamy więc, aż strona stoi w miejscu przez 0,2 s, i przesuwamy ją raz; w trakcie animacji wróciłaby na dół.
      const kont = document.querySelector('[data-testid="stAppScrollToBottomContainer"]') || document.scrollingElement;
      if (kont.scrollHeight !== wys) ile = 0;  // strona jeszcze się wczytuje (na serwerze trwa to dłużej)
      stale = kont.scrollTop === poz && kont.scrollHeight === wys ? stale + 1 : 0;
      poz = kont.scrollTop;
      wys = kont.scrollHeight;
      if (ile > 100) return clearInterval(goraTimer);  // 5 s od ostatniej zmiany wysokości
      if (poz > 0 && stale >= 4) {
        ustaw(kont, 0);
        stale = 0;
      }
    };
    // Krok liczymy razem z klatkami: w karcie w tle animacja Streamlita stoi, więc my też czekamy.
    const moj = goraTimer = setInterval(() => {
      if (czeka) return;
      czeka = true;
      requestAnimationFrame(() => {
        czeka = false;
        if (goraTimer === moj) krok();
      });
    }, 50);
  };
  ['wheel', 'touchstart', 'pointerdown', 'keydown'].forEach((zd) =>
    document.addEventListener(zd, () => { clearInterval(goraTimer); goraTimer = 0; clearInterval(window.__dgPrzewTimer); }, { capture: true, passive: true }));
  // Rozwijany panel (np. „Szybki start”) ma zostać w tym samym miejscu ekranu, a nie uciec w górę razem ze stroną.
  const panel = (ev) => ev.target.closest && ev.target.closest('[data-testid="stAppScrollToBottomContainer"] [data-testid="stExpander"] summary');
  const strona = () => document.querySelector('[data-testid="stAppScrollToBottomContainer"]');
  // Streamlit trzyma stronę z czatem przy dole: gdy strona jest na dole albo cała mieści się w oknie, każde jej
  // wydłużenie (np. rozwinięcie „Szybkiego startu”) przewija ją w dół, a skrypt niżej cofał ją do nagłówka panelu.
  // Po zwinięciu panelu strona zostaje przy dole, więc przy kolejnym rozwinięciu oba skrypty przeciągały stronę
  // w dół i w górę (skakanie). W pustej rozmowie nie ma czego pokazywać na dole, dlatego dopóki nie ma żadnej
  // wiadomości rozmówcy, przewinięcia zlecone przez Streamlit są pomijane. Nasze przewinięcia i ruchy użytkownika
  // (kółko myszy, palec, klawisze) działają normalnie; po pierwszej wiadomości Streamlit znów przewija sam.
  const natywny = Object.getOwnPropertyDescriptor(Element.prototype, 'scrollTop');
  let moje = false;
  const straz = (k) => {
    if (!k || k.__dgStraz || !natywny) return;
    k.__dgStraz = true;
    Object.defineProperty(k, 'scrollTop', {
      configurable: true,
      get() { return natywny.get.call(this); },
      set(v) {
        if (!moje && !document.querySelector(DYMKI)) return;  // Streamlit w pustej rozmowie
        natywny.set.call(this, v);
      },
    });
  };
  const ustaw = (k, v) => { moje = true; try { k.scrollTop = v; } finally { moje = false; } };
  straz(strona());
  setInterval(() => straz(strona()), 500);
  ['pointerdown', 'keydown'].forEach((zd) => document.addEventListener(zd, (ev) => {
    const k = panel(ev) && strona();
    if (k && k.scrollTop > 2 && k.scrollHeight - k.clientHeight - k.scrollTop < 2) ustaw(k, k.scrollTop - 2);  // odkleja od dołu
  }, { capture: true, passive: true }));
  document.addEventListener('click', (ev) => {
    const naglowek = panel(ev), k = strona();
    if (!naglowek || !k) return;
    // Tylko przy rozwijaniu. Przy zwijaniu strona robi się krótsza i przeglądarka sama ją podnosi; próba utrzymania
    // nagłówka w miejscu na chwilę cofała stronę w górę, a potem przeglądarka znów ją przesuwała (skakanie).
    const det = naglowek.closest('details');
    if (det && det.open) { clearInterval(goraTimer); return; }
    const bylo = naglowek.getBoundingClientRect().top;
    let ile = 0, stale = 0, poz = -1, wys = -1;
    clearInterval(goraTimer);
    goraTimer = setInterval(() => {
      ile += 1;
      if (ile > 40 || !naglowek.isConnected) return clearInterval(goraTimer);  // najdłużej 2 s
      stale = k.scrollTop === poz && k.scrollHeight === wys ? stale + 1 : 0;
      poz = k.scrollTop;
      wys = k.scrollHeight;
      const roznica = naglowek.getBoundingClientRect().top - bylo;
      if (stale >= 4 && Math.abs(roznica) > 4) {
        ustaw(k, k.scrollTop + roznica);
        stale = 0;
      }
    }, 50);
  }, true);
  let pusto = false;
  const szukaj = (poczatek) => {
    const brak = !document.querySelector(DYMKI);
    if (brak && !pusto) zostanNaGorze();
    pusto = brak;
    document.querySelectorAll(DYMKI).forEach((el) => {
      const k = klucz(el);
      if (k === 'st-key-uzytkownik_nowa') {  // ten sam klucz przy każdej wiadomości: liczy się nowy element
        if (el.dataset.dgWidziany) return;
        el.dataset.dgWidziany = '1';
      } else {
        if (widziane.has(k)) return;
        widziane.add(k);
      }
      if (!poczatek) przewin(el);
    });
  };
  szukaj(true);
  new MutationObserver(() => szukaj(false)).observe(document.body, { childList: true, subtree: true });
})();
</script>"""


# Lot okładki z karty na półkę (okrągły przycisk po lewej). Stały skrypt (bez danych od użytkownika i modelu), wstawiany przez
# st.html(..., unsafe_allow_javascript=True), więc działa na stronie, a nie w iframe.
# 1) Przy kliknięciu „Na półkę” zapamiętuje położenie i obrazek okładki z karty.
# 2) Gdy po odświeżeniu Streamlita przy przycisku półki pojawi się znacznik nowej gry (.dg-cel-nowy), kopia okładki
#    leci łukiem do przycisku, maleje i znika, a przycisk podskakuje.
# Przy „ogranicz ruch” nic nie robi (zmienia się tylko licznik).
SKRYPT_LOTU = """<script>
(() => {
  if (window.__dgLot) return;
  window.__dgLot = true;
  const bezRuchu = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let start = null;

  document.addEventListener('click', (ev) => {
    const przycisk = ev.target.closest && ev.target.closest('[class*="st-key-napolke_"] button');
    if (!przycisk || przycisk.disabled) return;
    const karta = przycisk.closest('[class*="st-key-karta_"]');
    const okladka = karta && karta.querySelector('.dg-karta-okladka');
    const id = karta && karta.className.match(/st-key-karta_[0-9a-f]+_(G[0-9]+)/);
    if (!okladka || !id) return;
    const r = okladka.getBoundingClientRect();
    start = { gid: id[1], x: r.left, y: r.top, w: r.width, h: r.height,
              tlo: getComputedStyle(okladka).backgroundImage, czas: Date.now() };
  }, true);

  const lec = (znacznik) => {
    znacznik.dataset.lot = '1';
    if (!start || start.gid !== znacznik.dataset.gid || Date.now() - start.czas > 8000 || bezRuchu()) return;
    const s = start;
    start = null;
    const kolko = znacznik.closest('.st-key-polka_kolko') || znacznik;
    const cel = kolko.getBoundingClientRect();
    const tw = cel.width * 0.7, th = tw * 1.3, tx = cel.left + (cel.width - tw) / 2, ty = cel.top + (cel.height - th) / 2;
    const znika = true;
    const kopia = document.createElement('div');
    kopia.className = 'dg-lot';
    kopia.style.backgroundImage = s.tlo;
    document.body.appendChild(kopia);
    const wierzch = Math.max(8, Math.min(s.y, ty) - 70);
    const lot = kopia.animate([
      { left: s.x + 'px', top: s.y + 'px', width: s.w + 'px', height: s.h + 'px',
        transform: 'rotate(0deg)', opacity: 1, borderRadius: '18px' },
      { left: (s.x + tx) / 2 + 'px', top: wierzch + 'px', width: (s.w + tw) / 2 + 'px', height: (s.h + th) / 2 + 'px',
        transform: 'rotate(-9deg)', opacity: 1, borderRadius: '14px', offset: 0.5 },
      { left: tx + 'px', top: ty + 'px', width: tw + 'px', height: th + 'px',
        transform: 'rotate(0deg)', opacity: znika ? 0 : 1, borderRadius: '6px 10px 10px 6px' }
    ], { duration: 850, easing: 'cubic-bezier(.45,.05,.25,1)', fill: 'forwards' });
    const koniec = () => {
      kopia.remove();
      kolko.classList.remove('dg-wyladowalo');
      void kolko.offsetWidth;  // ponowne uruchomienie animacji podskoku
      kolko.classList.add('dg-wyladowalo');
    };
    lot.onfinish = koniec;
    lot.oncancel = koniec;
  };

  const szukaj = () => document.querySelectorAll('.dg-polka-licznik.dg-cel-nowy:not([data-lot])').forEach(lec);
  new MutationObserver(szukaj).observe(document.body, { childList: true, subtree: true });
  szukaj();
})();
</script>"""
