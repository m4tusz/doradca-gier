"""Doradca gier: okno czatu w Streamlicie.

    streamlit run app.py

Silnikiem są chatbot.py i llm.py (bez zmian w logice). Klucz API wpisuje użytkownik w oknie „Ustawienia”.
Przy uruchomieniu na własnym komputerze klucz można też wpisać do pliku .env (wzór: .env.example) albo do zmiennej
środowiskowej DORADCA_KLUCZ: wtedy okno ustawień jest już wypełnione.
Klucz jest tylko w pamięci sesji (st.session_state): nie trafia do logów ani repozytorium (.env jest w .gitignore).
"""
import hashlib
import html
import json
import os
import re
import time
import uuid
from pathlib import Path
from urllib.parse import quote

import importlib

import streamlit as st
import streamlit.components.v1 as components

import chatbot
import dziennik
import llm
import wyglad
import wysylka


def odswiez_moduly():
    """Po wypchnięciu zmian Streamlit Cloud uruchamia nowy app.py, ale zostawia w pamięci stare chatbot.py, wyglad.py
    i pozostałe moduły. Przeładowujemy moduł, gdy jego plik zmienił się od ostatniego wczytania
    (kolejność: najpierw moduły, z których korzystają inne)."""
    for modul in (dziennik, llm, chatbot, wyglad, wysylka):
        czas = Path(modul.__file__).stat().st_mtime
        if getattr(modul, "_dg_czas_pliku", None) != czas:  # brak znacznika: moduł mógł zostać z poprzedniej wersji
            importlib.reload(modul)
            modul._dg_czas_pliku = czas


odswiez_moduly()
from dziennik import maskuj, teraz, wyczysc_stare_logi, zapisz_log  # noqa: E402 (po przeładowaniu)

KATALOG = Path(__file__).parent
KONFIG = json.loads((KATALOG / "konfiguracja.json").read_text(encoding="utf-8"))
DOSTAWCY = KONFIG["dostawcy"]
DNI_LOGOW = int(KONFIG.get("przechowywanie_logow_dni", 30))
EMAIL = KONFIG.get("kontakt_email", "")
WERSJE_OPIS = {"A3": "A3 (domyślna)", "A4": "A4 (do testu)", "A2": "A2", "A": "A", "B": "B"}
WYGASZANIE_MIN = float(KONFIG.get("wygaszanie_sesji_min", 30))  # po tylu minutach bez aktywności sesja wygasa
MAX_ZNAKOW = 1500
MAX_MAILTO = 1200  # dłuższe linki mailto nie otwierają się w części programów pocztowych

st.set_page_config(page_title="Doradca gier", page_icon=":material/sports_esports:", layout="wide",
                   initial_sidebar_state="collapsed")


@st.cache_resource(ttl=24 * 3600)
def sprzatanie_logow():
    """Raz na dobę (i przy starcie serwera) usuwa wpisy starsze niż 30 dni."""
    return wyczysc_stare_logi(DNI_LOGOW)


sprzatanie_logow()


# ---------------------------------------------------------------- stan sesji
def wiadomosc_bota(tekst, **kw):
    return {"id": uuid.uuid4().hex, "rola": "assistant", "tekst": tekst, "przyciski": kw.get("przyciski") or [],
            "propozycje": kw.get("propozycje") or [], "czlowiek": bool(kw.get("czlowiek")),
            "blad": bool(kw.get("blad")), "karty": kw.get("karty") or []}


def nowa_rozmowa():
    sid = uuid.uuid4().hex
    polka = st.session_state.stan.get("polka", []) if "stan" in st.session_state else []
    st.session_state.stan = chatbot.nowy_stan()
    st.session_state.stan["polka"] = polka  # półka zostaje po rozpoczęciu nowej rozmowy (tylko w tej sesji)
    st.session_state.sesja = hashlib.sha256(sid.encode()).hexdigest()[:10]  # anonimowy identyfikator do logów
    st.session_state.wiadomosci = [wiadomosc_bota(chatbot.T["powitanie"], przyciski=chatbot.PRZYCISKI_CZAS)]
    st.session_state.oczekujaca = None
    for k in ("k_czas", "k_energia", "k_platformy", "k_rodzaj", "k_nastroj"):
        st.session_state.pop(k, None)


if "stan" not in st.session_state:
    nowa_rozmowa()
ss = st.session_state
# ustawienia trzymamy poza widżetami, bo Streamlit kasuje stan widżetów z zamkniętego okna
KLUCZ_LOKALNY = llm.klucz_lokalny(KATALOG / ".env")  # na serwerze nie ma ani .env, ani zmiennej: pusty
WIEDZA = KONFIG.get("wiedza", {})  # opcjonalny zapasowy model (Gemini) do pytań, na które nie odpowie baza
USTAWIENIA_DOMYSLNE = {"klucz": KLUCZ_LOKALNY, "dostawca": KONFIG["domyslny_dostawca"],
                       "model": DOSTAWCY[KONFIG["domyslny_dostawca"]].get("model", ""), "wersja": "A3",
                       "klucz_gemini": "", "model_gemini": WIEDZA.get("model", "")}
for _k, _v in USTAWIENIA_DOMYSLNE.items():
    ss.setdefault(f"ust_{_k}", _v)

# wygaszanie sesji: po WYGASZANIE_MIN minutach bez aktywności usuwamy rozmowę i klucz z pamięci (półka zostaje).
# Streamlit odświeża stronę tylko po działaniu użytkownika, więc sprawdzamy to przy pierwszym działaniu po przerwie.
sesja_wygasla = time.time() - ss.get("ostatnia_aktywnosc", time.time()) > WYGASZANIE_MIN * 60
if sesja_wygasla:
    nowa_rozmowa()
    if ss.ust_klucz != KLUCZ_LOKALNY:
        ss.ust_klucz = ""
        ss.pop("klucz_status", None)
    ss.ust_klucz_gemini = ""
    ss.pop("gemini_status", None)
    ss.wiadomosci.insert(0, wiadomosc_bota(
        f"Poprzednia rozmowa wygasła po {WYGASZANIE_MIN:g} minutach bez aktywności, więc ją usunęliśmy"
        + (" razem z kluczem API. Wpisz klucz ponownie w „Ustawieniach”." if not ss.ust_klucz else ".")))
ss.ostatnia_aktywnosc = time.time()


# ---------------------------------------------------------------- pomocnicze
def formatuj(tekst, pogrub=True):
    """Tytuły w « » pogrubione. Znak $ jest zabezpieczony, bo Streamlit traktuje go jak wzór matematyczny."""
    tekst = str(tekst).replace("$", "\\$")
    return re.sub(r"«([^»]{1,80})»", r"**«\1»**", tekst) if pogrub else tekst


def zapisz_ocene(w):
    wartosc = ss.get(f"ocena_{w['id']}")
    if wartosc is None:
        return
    zapisz_log("oceny.jsonl", {"czas": teraz(), "sesja": ss.sesja, "ocena": int(wartosc) + 1,
                               "propozycje": w["propozycje"], "interfejs": "streamlit"})
    st.toast("Dziękujemy za ocenę. Pomoże nam ulepszać propozycje.", icon=":material/star:")


def szybka_odpowiedz(klucz_widzetu):
    wybor = ss.get(klucz_widzetu)
    if wybor:
        ss.oczekujaca = wybor


def otworz_formularz():
    ss.pokaz_formularz = True


# ---------------------------------------------------------------- szybki start (kafelki)
CZAS_KAFELKI = {"30 min": (30, "pół godziny"), "1 godzina": (60, "godzinę"), "2 godziny": (120, "dwie godziny"),
                "Cały wieczór": (180, "cały wieczór")}
ENERGIA_KAFELKI = {"Dużo energii": ("niskie", "dużo energii"), "Trochę zmęczenia": ("srednie", "trochę zmęczenia"),
                   "Mało sił": ("wysokie", "mało sił")}
PLATFORMY_KAFELKI = {"PC": ("PC", "PC"), "PlayStation": ("PlayStation", "PlayStation"), "Xbox": ("Xbox", "Xboksie"),
                     "Switch": ("Switch", "Switchu"), "Telefon": ("Mobile", "telefonie")}
NASTROJ_KAFELKI = {"Odprężenie": ("odprezenie", "odprężenie"), "Wciągnięcie": ("wciagniecie", "coś wciągającego"),
                   "Wyzwanie": ("wyzwanie", "wyzwanie"), "Śmiech": ("smiech", "coś zabawnego"),
                   "Emocje": ("emocje", "emocje"), "Rywalizacja": ("rywalizacja", "rywalizację")}
# rodzaj gry: wartość slotu „gatunki” i nazwa w wiadomości
RODZAJ_KAFELKI = {"Przygodowa": ("przygodowa", "przygodowa"), "Fabularna": ("fabularna", "z fabułą"), "RPG": ("rpg", "RPG"),
                  "Akcja": ("akcja", "akcja"), "Strzelanka": ("strzelanka", "strzelanka"),
                  "Battle royale": ("battle_royale", "battle royale"), "Bijatyka": ("bijatyka", "bijatyka"),
                  "Strategia": ("strategiczna", "strategia"),
                  "Logiczna": ("logiczna", "logiczna"), "Horror": ("horror", "horror"), "Wyścigi": ("wyscigowa", "wyścigi"),
                  "Sport": ("sportowa", "sportowa"), "Symulator": ("symulator", "symulator"),
                  "Survival": ("survival", "survival"), "Otwarty świat": ("otwarty_swiat", "otwarty świat")}


def _lacz(slowa, spojnik):
    return slowa[0] if len(slowa) == 1 else ", ".join(slowa[:-1]) + f" {spojnik} " + slowa[-1]


def szybki_start():
    """Kafelki wypełniają sloty od razu (bez zgadywania przez model) i wysyłają wiadomość złożoną z wyborów."""
    czas, energia = ss.get("k_czas"), ss.get("k_energia")
    platformy, nastroje, rodzaje = ss.get("k_platformy") or [], ss.get("k_nastroj") or [], ss.get("k_rodzaj") or []
    if not czas or not platformy:
        return
    sloty = ss.stan["sloty"]
    sloty["czas_min"] = CZAS_KAFELKI[czas][0]
    sloty["platformy"] = [PLATFORMY_KAFELKI[p][0] for p in platformy]
    if energia:
        sloty["zmeczenie"] = ENERGIA_KAFELKI[energia][0]
    if nastroje:
        sloty["nastroj"] = [NASTROJ_KAFELKI[n][0] for n in nastroje]
    if rodzaje:
        sloty["gatunki"] = [RODZAJ_KAFELKI[r][0] for r in rodzaje]
    zdanie = f"Mam {CZAS_KAFELKI[czas][1]}"
    if energia:
        zdanie += f" i {ENERGIA_KAFELKI[energia][1]}"
    zdanie += ", gram na " + _lacz([PLATFORMY_KAFELKI[p][1] for p in platformy], "i")
    if rodzaje:
        zdanie += ". Rodzaj gry: " + _lacz([RODZAJ_KAFELKI[r][1] for r in rodzaje], "albo")
    if nastroje:
        zdanie += ". Mam ochotę na " + _lacz([NASTROJ_KAFELKI[n][1] for n in nastroje], "albo")
    ss.oczekujaca = zdanie + "."


# ---------------------------------------------------------------- karty gier
TYTUL_GRY = {g["tytul"]: g for g in chatbot.KATALOG}


def dane_kart(propozycje, informacja=False):
    """Zapamiętuje przy wiadomości, czemu gra pasowała w chwili polecenia (stan rozmowy później się zmienia)."""
    karty = []
    for t in propozycje:
        g = TYTUL_GRY.get(t)
        if not g:
            continue
        tyg = ss.stan["sloty"]["tygodniowo_h"]
        karty.append({"id": g["id"], "powody": chatbot.powody(g, ss.stan), "sesje": chatbot.ile_sesji(g, ss.stan),
                      "czas_min": ss.stan["sloty"]["czas_min"], "posiadana": g["id"] in ss.stan["posiadane"],
                      "tygodnie": chatbot.zaokraglij(g["dlugosc_glowna_h"] / tyg) if tyg and g["dlugosc_glowna_h"] else None,
                      "tygodniowo_h": tyg, "informacja": informacja})
    return karty


def nie_dla_mnie(gid):
    g = chatbot.PO_ID[gid]
    if gid not in ss.stan["odrzucone"]:
        ss.stan["odrzucone"].append(gid)
    ss.stan["ostatnie"] = [gid]  # przy „popraw propozycję” odrzucona ma być tylko ta gra, a nie wszystkie z karty
    ss.oczekujaca = f"«{g['tytul']}» nie dla mnie. Poproszę coś innego."


# ---------------------------------------------------------------- półka z grami (tylko w session_state)
def na_polke(gid):
    tytul = chatbot.PO_ID[gid]["tytul"]
    if gid in ss.stan["polka"]:  # US_014, negatywny: bez dublowania, z informacją
        ss.ogloszenie = f"«{tytul}» już jest na Twojej półce."
        return
    ss.stan["polka"].append(gid)
    ss.polka_nowa = gid  # to pudełko wpada z animacją
    ss.ogloszenie = f"«{tytul}» trafiła na półkę."


def zdejmij_z_polki(gid):
    if gid in ss.stan["polka"]:
        ss.stan["polka"].remove(gid)
    ss.ogloszenie = f"«{chatbot.PO_ID[gid]['tytul']}» zdjęta z półki."


def wyczysc_polke():
    ss.stan["polka"] = []
    ss.pop("polka_potwierdz", None)
    ss.ogloszenie = "Półka jest pusta: zdjęliśmy z niej wszystkie gry."


def _gry_slowo(n):
    if n == 1:
        return "gra"
    return "gry" if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else "gier"


def lista_polki_txt(gry):
    wiersze = ["Moja półka z grami (Doradca gier)", f"Utworzono: {time.strftime('%d.%m.%Y %H:%M')}", ""]
    for nr, g in enumerate(gry, 1):
        dl = ("bez określonego końca" if g["bez_konca"] or not g["dlugosc_glowna_h"]
              else "główny wątek ok. " + f"{g['dlugosc_glowna_h']:g}".replace(".", ",") + " h")
        plat = ", ".join("telefon" if p == "Mobile" else p for p in g["platformy"])
        wiersze.append(f"{nr}. {g['tytul']} ({g['rok']}), {g['gatunek']}")
        wiersze.append(f"   Sesja ok. {g['sesja_min']} min, {dl}. Platformy: {plat}.")
    godziny = sum(g["dlugosc_glowna_h"] for g in gry if g["dlugosc_glowna_h"] and not g["bez_konca"])
    h = f"{godziny:g}".replace(".", ",")
    wiersze += ["", f"Razem: {len(gry)} {_gry_slowo(len(gry))}, ok. {h} h głównych wątków.",
                "Dane o długości pochodzą z katalogu Doradcy gier."]
    return "\n".join(wiersze) + "\n"


def otworz_polke():
    ss.pokaz_polke = True
    ss._polka_otwarta = False


def przycisk_polki():
    """Okrągły przycisk półki przyklejony do lewej krawędzi: otwiera półkę w okienku, więc nie trzeba przewijać
    na górę rozmowy, a po zamknięciu okienka zostajemy w tym samym miejscu. Widoczny, gdy na półce jest gra."""
    liczba = len(ss.stan["polka"])
    if not liczba:
        ss.pop("polka_nowa", None)
        return
    with st.container(key="polka_kolko"):
        st.html(wyglad.licznik_polki(liczba, ss.pop("polka_nowa", None)))
        st.button(f"Twoja półka: {liczba} {_gry_slowo(liczba)}", icon=":material/shelves:", key="p_polka",
                  on_click=otworz_polke, help="Otwórz półkę z grami")


@st.dialog("Twoja półka", width="large", on_dismiss="rerun")  # po zamknięciu odświeżamy licznik przy przycisku
def okno_polki():
    if not ss.get("_polka_otwarta"):  # świeże otwarcie: bez pytania o czyszczenie z poprzedniego razu
        ss.pop("polka_potwierdz", None)
    ss._polka_otwarta = True
    if not ss.stan["polka"]:
        st.info("Półka jest pusta. Kliknij „Na półkę” przy karcie gry, żeby ją tu odłożyć.", icon=":material/shelves:")
        return
    pokaz_polke()


def pokaz_polke():
    gry = [chatbot.PO_ID[i] for i in ss.stan["polka"]]
    nowa = None
    godziny = sum(g["dlugosc_glowna_h"] for g in gry if g["dlugosc_glowna_h"] and not g["bez_konca"])
    bez_konca = sum(1 for g in gry if g["bez_konca"] or not g["dlugosc_glowna_h"])
    with st.container(key="polka"):
        with st.container(key="polka_naglowek", horizontal=True, vertical_alignment="center"):
            st.html(wyglad.naglowek_polki(len(gry), _gry_slowo(len(gry)), godziny, bez_konca))
            st.download_button("Pobierz listę", lista_polki_txt(gry), file_name="polka_z_grami.txt",
                               mime="text/plain", icon=":material/download:", on_click="ignore", key="polka_pobierz")
            if not ss.get("polka_potwierdz"):
                st.button("Wyczyść półkę", icon=":material/delete_sweep:", key="polka_wyczysc",
                          on_click=lambda: ss.update(polka_potwierdz=True), help="Zdejmij wszystkie gry z półki")
        if ss.get("polka_potwierdz"):  # jedno potwierdzenie, bo tego nie da się cofnąć
            with st.container(key="polka_potwierdzenie", horizontal=True, vertical_alignment="center"):
                st.markdown(f"Zdjąć z półki wszystkie gry ({len(gry)})? Tego nie da się cofnąć.")
                st.button("Tak, wyczyść", type="primary", icon=":material/delete_sweep:", key="polka_tak",
                          on_click=wyczysc_polke)
                st.button("Anuluj", key="polka_anuluj", on_click=lambda: ss.pop("polka_potwierdz", None))
        with st.container(key="polka_pudelka", horizontal=True, gap=None):
            for g in gry:
                with st.container(key=f"pudelko_{g['id']}"):
                    st.html(wyglad.pudelko(g, nowe=g["id"] == nowa))
                    st.button(f"Zdejmij «{g['tytul']}» z półki", key=f"zdejmij_{g['id']}", icon=":material/close:",
                              on_click=zdejmij_z_polki, args=(g["id"],), help="Zdejmij z półki")


def pokaz_karte(k, aktywna, id_wiad):
    g = chatbot.PO_ID[k["id"]]
    with st.container(border=True, key=f"karta_{id_wiad}_{g['id']}"):
        st.html(wyglad.karta(g, k, ss.stan["sloty"]["platformy"]))
        if not k.get("informacja"):  # karta gry, o którą pytano, nie jest propozycją: bez „Czemu to polecamy?”
            with st.expander("Czemu to polecamy?", icon=":material/auto_awesome:"):
                powody = k["powody"] or ["Najlepiej pasuje do tego, co wiemy o Tobie, spośród gier z naszej bazy."]
                st.markdown("\n".join(f"- {formatuj(p, pogrub=False)}" for p in powody))
        with st.container(horizontal=True, gap="small", key=f"akcje_{id_wiad}_{g['id']}"):
            if g["id"] in ss.stan["polka"]:
                st.button("Na półce", key=f"napolke_{id_wiad}_{g['id']}", icon=":material/bookmark_added:",
                          on_click=na_polke, args=(g["id"],), width="stretch",
                          help=f"«{g['tytul']}» już jest na Twojej półce")
            else:
                st.button("Na półkę", key=f"napolke_{id_wiad}_{g['id']}", icon=":material/bookmark_add:",
                          on_click=na_polke, args=(g["id"],), width="stretch",
                          help=f"Odłóż «{g['tytul']}» na swoją półkę. Nie polecimy jej ponownie.")
            if aktywna and not k.get("informacja"):
                st.button("Nie dla mnie", key=f"nie_{id_wiad}_{g['id']}", icon=":material/thumb_down:",
                          on_click=nie_dla_mnie, args=(g["id"],), width="stretch",
                          help=f"Odrzuć «{g['tytul']}» i poproś o inną propozycję")


def pisanie(tekst):
    """Efekt pisania na żywo. Tekst jest już sprawdzony przez walidator, więc pokazujemy tylko gotowe słowa."""
    slowa = re.split(r"(\s+)", tekst)
    przerwa = min(0.03, 1.2 / max(1, len(slowa)))
    for s in slowa:
        yield s
        time.sleep(przerwa)


def tekst_rozmowy():
    return [maskuj(f"{'Użytkownik' if m['role'] == 'user' else 'Chatbot'}: {m['content']}")
            for m in ss.stan["historia"]]


def ustawienia_smtp():
    """Skrzynka do wysyłki zgłoszeń z sekretów Streamlit (nie z repozytorium). Brak sekretów → pusty słownik."""
    try:
        return dict(st.secrets.get("smtp", {}))
    except Exception:  # brak pliku secrets.toml przy uruchomieniu lokalnym
        return {}


# Limit wysyłek formularza (ochrona skrzynki zespołu przed zasypaniem, np. w czasie red teamingu).
# Dotyczy tylko wysyłki przez aplikację; program pocztowy użytkownika (mailto) działa bez limitu.
LIMIT_ZGLOSZEN_ROZMOWA = 3   # wysyłek z jednej rozmowy (sesji)
ODSTEP_ZGLOSZEN_S = 60       # najmniej sekund między wysyłkami z jednej rozmowy
LIMIT_ZGLOSZEN_GODZINA = 20  # wysyłek z całej aplikacji w ciągu godziny


@st.cache_resource
def wysylki_aplikacji():
    """Czasy wysyłek z całej aplikacji (wspólne dla wszystkich sesji, tylko w pamięci serwera)."""
    return []


def limit_zgloszen():
    """Komunikat, gdy kolejna wysyłka przekroczyłaby limit; None, gdy można wysłać."""
    t = time.time()
    moje = ss.setdefault("zgloszenia_czasy", [])
    wszystkie = wysylki_aplikacji()
    wszystkie[:] = [x for x in wszystkie if t - x < 3600]
    if len(moje) >= LIMIT_ZGLOSZEN_ROZMOWA:
        return (f"Z jednej rozmowy można wysłać najwyżej {LIMIT_ZGLOSZEN_ROZMOWA} wiadomości do zespołu. "
                f"Jeśli to pilne, napisz bezpośrednio na adres {EMAIL}.")
    if moje and t - moje[-1] < ODSTEP_ZGLOSZEN_S:
        return f"Kolejną wiadomość do zespołu możesz wysłać za {int(ODSTEP_ZGLOSZEN_S - (t - moje[-1])) + 1} s."
    if len(wszystkie) >= LIMIT_ZGLOSZEN_GODZINA:
        return (f"Zespół dostał w ostatniej godzinie dużo wiadomości, więc wysyłka z aplikacji jest chwilowo wstrzymana. "
                f"Napisz bezpośrednio na adres {EMAIL}.")
    return None


def zapisz_wysylke():
    t = time.time()
    ss.setdefault("zgloszenia_czasy", []).append(t)
    wysylki_aplikacji().append(t)


@st.dialog("Porozmawiaj z człowiekiem")
def formularz_czlowiek():
    smtp = ustawienia_smtp()
    wysylamy = wysylka.skonfigurowana(smtp)  # US_016: zgłoszenie wysyła aplikacja; bez skrzynki: program pocztowy
    st.write("Opisz sprawę, a przekażemy ją zespołowi projektu. Zespół odpowie e-mailem w ciągu 2 dni roboczych.")
    st.caption("To kontakt z zespołem, który tworzy chatbota, a nie wsparcie psychologiczne. "
               "W kryzysie zadzwoń do Centrum Wsparcia: 800 70 2222 (bezpłatnie, całą dobę).")
    opis = st.text_area("Opisz sprawę", max_chars=2000,
                        placeholder="np. chatbot polecił grę, której nie ma na Switchu")
    zgoda = st.checkbox("Zgadzam się na przekazanie sprawy zespołowi razem z treścią tej rozmowy "
                        "(e-maile i numery telefonów w rozmowie zostaną ukryte)")
    adres = ""
    if zgoda:  # US_015: przy zgodzie pytamy o adres do odpowiedzi i mówimy, do czego go użyjemy
        adres = st.text_input("Adres e-mail do odpowiedzi (opcjonalnie)", max_chars=120,
                              placeholder="np. adres@example.com")
        st.caption("Użyjemy go tylko po to, żeby odpowiedzieć na tę sprawę. Nie zapisujemy go w logach. "
                   + ("Bez adresu zespół nie będzie mógł Ci odpowiedzieć." if wysylamy
                      else "Bez adresu zespół odpowie na adres, z którego wyślesz e-mail."))
    with st.container(horizontal_alignment="center"):
        wyslij = st.button("Wyślij wiadomość do zespołu", type="primary", icon=":material/send:",
                           key="wyslij_zgloszenie")
        if not wysylamy:
            st.caption("Otworzymy Twój program pocztowy z gotową wiadomością do zespołu.")
    if not wyslij:
        return
    brak_adresu_zespolu = "UZUPELNIJ" in EMAIL or "@" not in EMAIL
    if not zgoda:  # US_015, negatywny: bez zgody niczego nie przekazujemy, tylko podajemy adres zespołu
        zapisz_log("zgloszenia.jsonl", {"czas": teraz(), "sesja": ss.sesja, "zgoda_na_przekazanie": False,
                                        "interfejs": "streamlit"})
        st.info(f"Bez zgody niczego nie przekazujemy. Jeśli chcesz, napisz do zespołu bezpośrednio: {EMAIL}")
        if brak_adresu_zespolu:
            st.warning("Adres zespołu nie jest jeszcze uzupełniony w konfiguracji.")
        if opis.strip():
            st.caption("Twój opis możesz skopiować i wysłać na ten adres:")
            st.code(opis.strip(), language=None, wrap_lines=True)
        ss.wiadomosci.append(wiadomosc_bota(
            f"Nie przekazaliśmy sprawy zespołowi. Jeśli zechcesz, napisz na adres {EMAIL}: zespół odpowie w ciągu 2 dni roboczych."))
        return
    if not opis.strip():
        st.error("Opisz sprawę w jednym zdaniu.")
        return
    adres = adres.strip()
    if adres and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", adres):
        st.error("Sprawdź adres e-mail do odpowiedzi albo zostaw to pole puste.")
        return
    if wysylamy and (blokada := limit_zgloszen()):
        st.warning(blokada, icon=":material/schedule:")
        return
    rozmowa = tekst_rozmowy()
    tresc = ((f"Adres do odpowiedzi: {adres}\n\n" if adres else "") + maskuj(opis.strip())
             + "\n\nRozmowa z chatbotem:\n" + "\n".join(rozmowa))
    wyslano = False
    if wysylamy:
        with st.spinner("Wysyłamy wiadomość do zespołu…"):
            try:
                wysylka.wyslij(smtp, EMAIL, "Doradca gier: zgłoszenie", tresc, odpowiedz_do=adres)
                wyslano = True
                zapisz_wysylke()
            except wysylka.BladWysylki as e:
                print(f"[wysyłka zgłoszenia] nie udało się: {e}", flush=True)
    zapisz_log("zgloszenia.jsonl", {"czas": teraz(), "sesja": ss.sesja, "opis": maskuj(opis.strip()),
                                    "zgoda_na_przekazanie": True, "rozmowa": rozmowa,
                                    "podano_adres_do_odpowiedzi": bool(adres), "wyslano": wyslano,
                                    "interfejs": "streamlit"})
    if wyslano:  # US_016: potwierdzenie tylko po udanej wysyłce
        st.success("Wysłaliśmy wiadomość do zespołu. "
                   + ("Odpowiedź przyjdzie na podany adres w ciągu 2 dni roboczych." if adres
                      else f"Nie podano adresu do odpowiedzi, więc zespół nie odpowie. Jeśli chcesz odpowiedzi, napisz na adres {EMAIL}."),
                   icon=":material/check_circle:")
        ss.wiadomosci.append(wiadomosc_bota(
            "Wysłaliśmy Twoją sprawę do zespołu. " + ("Odpowiedź przyjdzie e-mailem w ciągu 2 dni roboczych." if adres
                                                     else f"Jeśli chcesz odpowiedzi, napisz na adres {EMAIL}.")))
        return
    krotka = tresc if len(tresc) <= MAX_MAILTO else tresc[:MAX_MAILTO] + "\n(rozmowa skrócona, pełna treść w oknie zgłoszenia)"
    if wysylamy:  # US_016, negatywny: bez potwierdzenia, z informacją o problemie i adresem zespołu
        st.error(f"Nie udało się wysłać wiadomości. Wyślij ją ze swojej poczty przyciskiem poniżej albo napisz na adres {EMAIL}.")
    else:
        st.success("Wiadomość jest gotowa. Otwórz ją w poczcie przyciskiem poniżej i wyślij. "
                   "Zespół odpowie w ciągu 2 dni roboczych.")
    if not adres:
        st.info(f"Nie podano adresu do odpowiedzi, więc zespół odpowie na adres, z którego wyślesz e-mail. "
                f"Adres zespołu: {EMAIL}")
    if brak_adresu_zespolu:
        st.warning("Adres zespołu nie jest jeszcze uzupełniony w konfiguracji.")
    st.link_button("Otwórz e-mail do zespołu",
                   f"mailto:{EMAIL}?subject={quote('Doradca gier: zgłoszenie')}&body={quote(krotka)}")
    st.caption("Jeśli przycisk nie otwiera poczty, skopiuj treść i wyślij ją na adres: " + EMAIL)
    st.code(tresc, language=None, wrap_lines=True)
    ss.wiadomosci.append(wiadomosc_bota(
        "Twoja sprawa jest gotowa do wysłania zespołowi. Po wysłaniu e-maila odpowiedź przyjdzie w ciągu 2 dni roboczych."))


# ---------------------------------------------------------------- okno ustawień
def otworz_ustawienia():
    ss.pokaz_ustawienia = True


def _zapamietaj(nazwa):
    """Kopiuje wartość z widżetu okna do trwałego ustawienia (od razu, bez osobnego „Zapisz”)."""
    wartosc = ss.get(f"_ust_{nazwa}")
    if nazwa in ("klucz", "klucz_gemini"):
        wartosc = "".join(str(wartosc or "").split())
        ss.pop("klucz_status" if nazwa == "klucz" else "gemini_status", None)
    if nazwa == "wersja" and not wartosc:
        wartosc = "A3"
    ss[f"ust_{nazwa}"] = wartosc
    if nazwa == "dostawca":  # inny dostawca: jego domyślny model
        ss.ust_model = ss[f"_ust_model"] = DOSTAWCY[wartosc].get("model", "")


def _url_dostawcy():
    return os.environ.get("DORADCA_API_URL", DOSTAWCY[ss.ust_dostawca]["url"])


def wczytaj_plik_profilu():
    """Profil z pliku (zapisany wcześniej przyciskiem „Zapisz profil do pliku”) dopisujemy do tej rozmowy."""
    plik = ss.get(f"plik_profilu_{ss.get('profil_nr', 0)}")
    if plik is None:
        return
    try:
        tekst = chatbot.wczytaj_profil(ss.stan, plik.getvalue())
    except ValueError as e:
        ss.profil_komunikat = ("blad", str(e))
    else:
        ss.profil_komunikat = ("ok", tekst)
        ss.wiadomosci.append(wiadomosc_bota(tekst))
        zapisz_log("rozmowy.jsonl", {"czas": teraz(), "sesja": ss.sesja, "intencja": "profil_z_pliku",
                                     "interfejs": "streamlit"})  # sam fakt wczytania, bez treści pliku
    ss.profil_nr = ss.get("profil_nr", 0) + 1  # nowe pole wyboru pliku (bez starego pliku)


def _url_gemini():
    return os.environ.get("DORADCA_GEMINI_URL", WIEDZA.get("url", ""))


@st.dialog("Ustawienia", width="medium", on_dismiss="rerun")  # zamknięcie krzyżykiem albo Esc też odblokowuje pole wiadomości
def okno_ustawien():
    dostawca = DOSTAWCY[ss.ust_dostawca]
    polaczenie, rozmowa, prywatnosc = st.tabs([":material/key: Połączenie", ":material/forum: Rozmowa",
                                               ":material/shield_lock: Prywatność"])
    with polaczenie:
        st.text_input("Klucz API", type="password", key="_ust_klucz", placeholder="wklej swój klucz, np. gsk_…",
                      autocomplete="off", on_change=_zapamietaj, args=("klucz",))
        st.caption(f"Nie masz klucza? [Weź darmowy klucz {dostawca['nazwa'].split(' ')[0]}]({dostawca.get('klucz_url', '#')}): "
                   "logowanie kontem Google albo GitHub, bez karty. Klucz jest tylko w pamięci tej sesji "
                   "i nie trafia do plików ani logów.")
        if KLUCZ_LOKALNY and ss.ust_klucz == KLUCZ_LOKALNY:
            st.caption("Klucz wczytaliśmy z pliku .env (albo ze zmiennej DORADCA_KLUCZ) na tym komputerze.")
        status = ss.get("klucz_status")
        if status == "ok":
            st.success("Klucz działa. Możesz zamknąć okno i pisać.", icon=":material/check_circle:")
        elif status == "zly":
            st.error("Dostawca odrzucił ten klucz. Sprawdź, czy skopiowano go w całości.", icon=":material/error:")
        elif status == "siec":
            st.warning("Nie udało się sprawdzić klucza (brak połączenia). Zapisaliśmy go i spróbujemy przy pierwszej wiadomości.",
                       icon=":material/wifi_off:")
        with st.expander("Zaawansowane: dostawca i model", icon=":material/tune:"):
            k1, k2 = st.columns(2)
            nazwy = list(DOSTAWCY)
            k1.selectbox("Dostawca", nazwy, key="_ust_dostawca", format_func=lambda k: DOSTAWCY[k]["nazwa"],
                         on_change=_zapamietaj, args=("dostawca",))
            k2.text_input("Model", key="_ust_model", on_change=_zapamietaj, args=("model",))
            if not ss.ust_model:
                st.warning("Wpisz nazwę modelu tego dostawcy.")
            if WIEDZA:
                st.text_input("Model Gemini", key="_ust_model_gemini", on_change=_zapamietaj, args=("model_gemini",))
        if WIEDZA:
            st.markdown("**Opcjonalnie: zapasowy klucz Gemini**")
            st.text_input("Klucz Gemini", type="password", key="_ust_klucz_gemini", placeholder="opcjonalny, np. AIza…",
                          autocomplete="off", on_change=_zapamietaj, args=("klucz_gemini",))
            st.caption("Nie jest potrzebny. Na pytania o fabułę, świat gry, porady albo premiery chatbot szuka odpowiedzi "
                       "w internecie na kluczu Groq. Gdy to się nie uda (na przykład przez limit), odpowie Gemini, "
                       "a bez klucza Gemini model Groq z własnej wiedzy. "
                       f"[Weź darmowy klucz Gemini]({WIEDZA.get('klucz_url', '#')}) w Google AI Studio, bez karty "
                       "i bez włączania płatności. Zaloguj się prywatnym kontem Google: konta uczelniane i firmowe "
                       "często mają AI Studio wyłączone. Na darmowym planie Google może wykorzystywać treść pytań do "
                       "ulepszania swoich usług, dlatego wysyłamy do Gemini tylko samo pytanie o grę, bez reszty rozmowy.")
            gstatus = ss.get("gemini_status")
            if gstatus == "ok":
                st.success("Klucz Gemini działa.", icon=":material/check_circle:")
            elif gstatus == "zly":
                st.error("Google odrzucił ten klucz Gemini. Sprawdź, czy skopiowano go w całości.", icon=":material/error:")
            elif gstatus == "siec":
                st.warning("Nie udało się sprawdzić klucza Gemini. Zapisaliśmy go i spróbujemy przy pierwszym pytaniu.",
                           icon=":material/wifi_off:")
    with rozmowa:
        st.segmented_control("Wersja promptu", list(WERSJE_OPIS), key="_ust_wersja", on_change=_zapamietaj,
                             args=("wersja",), format_func=WERSJE_OPIS.get)
        st.caption("A3 to wersja wybrana w teście rundy 3 (lepsza od A2 w 5 pytaniach, gorsza w 2). "
                   "A4 to A3 z poprawkami po rundzie 3, jeszcze nieprzetestowana. A2, A i B zostają do porównań.")
        st.markdown("**Co chatbot o Tobie wie**")
        st.info(chatbot.opis_profilu(ss.stan), icon=":material/person_search:")
        st.caption("Te informacje są tylko w tej rozmowie. „Nowa rozmowa” je usuwa.")
        st.markdown("**Twój profil w pliku**")
        st.caption("Zapisz platformy, gatunki, lubiane i posiadane gry oraz półkę do pliku, a przy następnej wizycie "
                   "wczytaj go, zamiast pisać wszystko od nowa. Plik zostaje na Twoim urządzeniu: nie zapisujemy go "
                   "na serwerze. Nie ma w nim danych osobowych ani czasu i zmęczenia z dzisiejszego dnia.")
        st.download_button("Zapisz profil do pliku", json.dumps(chatbot.profil_do_pliku(ss.stan), ensure_ascii=False, indent=1),
                           file_name="doradca_gier_profil.json", mime="application/json", icon=":material/download:",
                           on_click="ignore", key="profil_zapisz", use_container_width=True)
        st.file_uploader("Wczytaj profil z pliku", type=["json"], key=f"plik_profilu_{ss.get('profil_nr', 0)}",
                         on_change=wczytaj_plik_profilu, help="Plik doradca_gier_profil.json zapisany przyciskiem wyżej")
        rodzaj, komunikat = ss.pop("profil_komunikat", (None, None))
        if rodzaj == "ok":
            st.success(formatuj(komunikat), icon=":material/check_circle:")
        elif rodzaj == "blad":
            st.error(komunikat, icon=":material/error:")
    with prywatnosc:
        st.markdown(
            "- Rozmawiasz z programem opartym na sztucznej inteligencji.\n"
            "- Nie podawaj danych osobowych (imienia i nazwiska, adresu, telefonu).\n"
            "- Treść rozmowy trafia do dostawcy modelu (Groq) i do serwera aplikacji. "
            "Oba mogą działać poza Unią Europejską.\n"
            "- Gdy pytasz o coś, czego nie ma w naszej bazie gier (na przykład o fabułę albo porady), Groq szuka odpowiedzi "
            "w internecie przez wyszukiwarkę Exa. E-maile i numery telefonów w pytaniu ukrywamy.\n"
            "- Jeśli wpiszesz klucz Gemini, takie pytania mogą trafić też do Google (Gemini), "
            "bez reszty rozmowy i z ukrytymi e-mailami i numerami telefonów. Na darmowym planie Google może "
            "wykorzystywać je do ulepszania swoich usług.\n"
            "- Klucz API jest tylko w pamięci tej sesji i nie trafia do logów.\n"
            "- Okładki gier ładują się z serwerów sklepu Steam (Valve), więc Twoja przeglądarka łączy się z nimi.\n"
            f"- Logi rozmów są anonimowe, z ukrytymi e-mailami i numerami telefonów. Usuwamy je po {DNI_LOGOW} dniach.\n"
            "- Na darmowym serwerze (Streamlit Community Cloud) dysk nie jest trwały, "
            "więc logi znikają przy każdym ponownym uruchomieniu aplikacji.")
        st.caption("Projekt zaliczeniowy zespołu Jakuby. Kod przygotowano z pomocą asystenta AI (Claude).")
    if st.button("Gotowe", type="primary", icon=":material/check:", use_container_width=True):
        if ss.ust_klucz and ss.get("klucz_status") != "ok":
            try:
                llm.sprawdz_klucz(_url_dostawcy(), ss.ust_klucz)
                ss.klucz_status = "ok"
            except llm.LLMError as e:
                ss.klucz_status = "zly" if e.rodzaj == "klucz" else "siec"
        if ss.ust_klucz_gemini and ss.get("gemini_status") != "ok":
            try:
                llm.sprawdz_klucz(_url_gemini(), ss.ust_klucz_gemini)
                ss.gemini_status = "ok"
            except llm.LLMError as e:
                ss.gemini_status = "zly" if e.rodzaj == "klucz" else "siec"
        if ss.get("klucz_status") == "zly" or (ss.ust_klucz_gemini and ss.get("gemini_status") == "zly"):
            st.rerun(scope="fragment")  # okno zostaje otwarte z komunikatem o złym kluczu
        st.rerun()


def pokaz_okno_ustawien():
    for nazwa in USTAWIENIA_DOMYSLNE:  # widżety okna zaczynają od zapisanych wartości
        ss[f"_ust_{nazwa}"] = ss[f"ust_{nazwa}"]
    okno_ustawien()


dostawca = DOSTAWCY[ss.ust_dostawca]
klucz, model, wersja = ss.ust_klucz, ss.ust_model.strip(), ss.ust_wersja


def nowa_rozmowa_klik():
    nowa_rozmowa()


# pływający pasek przycisków w prawym górnym rogu
with st.container(key="pasek", horizontal=True, gap="small"):
    st.button("Ustawienia", icon=":material/settings:", on_click=otworz_ustawienia, key="p_ustawienia",
              help="Klucz API, model, wersja promptu, prywatność")
    st.button("Nowa rozmowa", icon=":material/refresh:", on_click=nowa_rozmowa_klik, key="p_nowa",
              help="Zacznij od nowa i usuń to, co chatbot o Tobie wie (półka zostaje)")
    st.button("Porozmawiaj z człowiekiem", icon=":material/support_agent:", on_click=otworz_formularz, key="p_czlowiek",
              help="Napisz do zespołu projektu (odpowiedź e-mailem w ciągu 2 dni roboczych)")


# ---------------------------------------------------------------- czat
start_widoczny = not any(w["rola"] == "user" for w in ss.wiadomosci)
st.html(wyglad.styl(st.context.theme.type or "dark"))
st.html(wyglad.naglowek(maly=not start_widoczny))
przycisk_polki()
# zmiany na półce: dymek Streamlita ma role="alert", więc czytnik ekranu od razu go ogłasza
if ogloszenie := ss.pop("ogloszenie", None):
    st.toast(ogloszenie, icon=":material/shelves:")

if not klucz:
    with st.container(key="bez_klucza", horizontal=True, vertical_alignment="center"):
        st.markdown("**Zacznij od klucza API.** Darmowy klucz Groq dostaniesz w minutę na "
                    f"[console.groq.com/keys]({DOSTAWCY['groq']['klucz_url']}): zaloguj się kontem Google albo GitHub, "
                    "kliknij „Create API Key” i skopiuj klucz.")
        st.button("Wpisz klucz", type="primary", icon=":material/key:", on_click=otworz_ustawienia, key="wpisz_klucz")
AVATAR = {"assistant": ":material/sports_esports:", "user": ":material/person:"}
gotowy = bool(klucz and model)
ostatnia = len(ss.wiadomosci) - 1
for i, w in enumerate(ss.wiadomosci):
    with st.chat_message(w["rola"], avatar=AVATAR[w["rola"]]):
        if w.get("blad"):
            st.error(formatuj(w["tekst"]))
        elif w["rola"] == "user":
            with st.container(key=f"uzytkownik_{w['id']}"):
                st.markdown(formatuj(w["tekst"], pogrub=False))
        else:
            st.markdown(wyglad.tekst_z_podpowiedziami(w["tekst"]), unsafe_allow_html=True)
        if w.get("karty"):
            kolumny = st.columns(max(2, len(w["karty"])))  # jedna karta nie rozciąga się na całą szerokość
            for kol, k in zip(kolumny, w["karty"]):
                with kol:
                    pokaz_karte(k, aktywna=i == ostatnia and gotowy, id_wiad=w["id"])
        if w.get("propozycje"):
            st.caption("Jak trafne są te propozycje?")
            st.feedback("stars", key=f"ocena_{w['id']}", on_change=zapisz_ocene, args=(w,))
        if w.get("czlowiek"):
            st.button("Porozmawiaj z człowiekiem", key=f"czl_{w['id']}", on_click=otworz_formularz)
        if i == ostatnia and ss.stan.get("zakonczona"):
            st.button("Nowa rozmowa", key=f"nowa_{w['id']}", type="primary", icon=":material/refresh:",
                      on_click=nowa_rozmowa_klik)
        elif i == ostatnia and w.get("przyciski") and not start_widoczny:
            kp = f"szybkie_{w['id']}"
            st.pills("Szybka odpowiedź", w["przyciski"], key=kp, on_change=szybka_odpowiedz, args=(kp,),
                     label_visibility="collapsed", disabled=not gotowy)

if start_widoczny and not ss.stan.get("zakonczona"):
    with st.container(key="szybki_start"), \
            st.expander("Pierwszy raz tutaj? Szybki start: wybierz kafelki zamiast pisać", icon=":material/bolt:"):
        st.caption("Dla osób, które są tu pierwszy raz albo nie wiedzą, co napisać: wystarczy czas i platforma, "
                   "a rodzaj gry, energię i nastrój dodaj, jeśli chcesz. Możesz też od razu napisać własnymi słowami w polu na dole. "
                   "Masz zapisany profil? Wczytaj go w „Ustawieniach”, w zakładce „Rozmowa”.")
        st.segmented_control("Ile masz czasu?", list(CZAS_KAFELKI), key="k_czas")
        st.pills("Na czym grasz?", list(PLATFORMY_KAFELKI), selection_mode="multi", key="k_platformy")
        st.pills("Jaki rodzaj gry? (opcjonalnie)", list(RODZAJ_KAFELKI), selection_mode="multi", key="k_rodzaj")
        st.segmented_control("Ile masz dziś energii? (opcjonalnie)", list(ENERGIA_KAFELKI), key="k_energia")
        st.pills("Na co masz ochotę? (opcjonalnie)", list(NASTROJ_KAFELKI), selection_mode="multi", key="k_nastroj")
        brakuje = [n for n, v in (("czas", ss.get("k_czas")), ("platformę", ss.get("k_platformy"))) if not v]
        st.button("Pokaż propozycje", type="primary", icon=":material/arrow_forward:", on_click=szybki_start,
                  disabled=bool(brakuje) or not gotowy, use_container_width=True)
        if not gotowy:
            st.caption("Najpierw wpisz klucz API (przycisk „Ustawienia” u góry).")
        elif brakuje:
            st.caption("Wybierz jeszcze " + " i ".join(brakuje) + ".")


OGLOSZENIE_JS = """<script>
(function () {
  const d = window.parent.document, tekst = __TEKST__;
  let r = d.getElementById("dg-ogloszenia");
  if (!r) {  // pierwszy raz: region z obecną treścią, bez ogłaszania powitania
    r = d.createElement("div");
    r.id = "dg-ogloszenia";
    r.setAttribute("role", "status");
    r.setAttribute("aria-live", "polite");
    r.setAttribute("aria-atomic", "true");
    r.style.cssText = "position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap";
    r.dataset.ostatni = tekst;
    r.textContent = tekst;
    d.body.appendChild(r);
    return;
  }
  if (r.dataset.ostatni === tekst) return;
  r.dataset.ostatni = tekst;
  r.textContent = "";
  setTimeout(function () { r.textContent = tekst; }, 150);  // zmiana treści po krótkiej przerwie: czytnik ją ogłasza
})();
</script>"""

# NFR-A11Y-003: czytnik ekranu ogłasza nową odpowiedź. Region aria-live musi istnieć na stałe, a zmieniać się ma tylko
# jego tekst: Streamlit przy każdej odpowiedzi tworzy swoje elementy od nowa, a VoiceOver nie czyta regionu, który pojawia się
# razem z treścią (test 9.12.2026). Dlatego region zakładamy raz w dokumencie strony i podmieniamy w nim tekst.
ostatni_bot = next((w["tekst"] for w in reversed(ss.wiadomosci) if w["rola"] == "assistant"), "")
components.html(OGLOSZENIE_JS.replace("__TEKST__", json.dumps("Doradca gier: " + re.sub(r"\[([^\]]+)\]\(https://[^)]*\)", r"\1", ostatni_bot)).replace("</", "<\\/")),
                height=0)

st.caption("Rozmawiasz z programem opartym na sztucznej inteligencji. Nie podawaj danych osobowych.")

zakonczona = bool(ss.stan.get("zakonczona"))
wpisana = st.chat_input("Rozmowa zakończona: kliknij „Nowa rozmowa”" if zakonczona
                        else "Napisz, ile masz czasu i na co masz ochotę…",
                        max_chars=MAX_ZNAKOW, disabled=not gotowy or zakonczona)
wiadomosc = None if sesja_wygasla or zakonczona else (wpisana or ss.oczekujaca)  # po wygaśnięciu nie wysyłamy
ss.oczekujaca = None

if wiadomosc and gotowy:
    ss.wiadomosci.append({"id": uuid.uuid4().hex, "rola": "user", "tekst": wiadomosc})
    with st.chat_message("user", avatar=AVATAR["user"]):
        with st.container(key="uzytkownik_nowa"):
            st.markdown(formatuj(wiadomosc, pogrub=False))
    ust = {"url": os.environ.get("DORADCA_API_URL", dostawca["url"]), "klucz": klucz, "model": model,
           "model_nlu": dostawca.get("model_nlu", ""), "wersja": wersja if wersja in chatbot.WERSJE else "A3",
           "internet": bool(dostawca.get("internet")) and model.startswith("openai/gpt-oss"),
           "wiedza": {"url": _url_gemini(), "klucz": ss.ust_klucz_gemini, "model": ss.ust_model_gemini.strip(),
                      "poradniki": WIEDZA.get("poradniki", True)} if WIEDZA else None}
    start = time.monotonic()
    with st.chat_message("assistant", avatar=AVATAR["assistant"]):
        miejsce = st.empty()  # kropki „pisze”, a gdy znamy platformę, także szkielety kart
        szkielety = bool(ss.stan["sloty"]["platformy"])
        miejsce.html(wyglad.pisze(szkielety=szkielety))
        # US_020: po 10 s „Jeszcze chwilę…”, po 45 s komunikat o awarii (budżet pilnuje chatbot i llm)
        wynik, ss.stan = chatbot.odpowiedz_z_czasem(
            ss.stan, wiadomosc[:MAX_ZNAKOW * 2], ust,
            pokaz=lambda _: miejsce.html(wyglad.pisze(szkielety=szkielety, dluzej=True)))
        miejsce.empty()
        czas_ms = round((time.monotonic() - start) * 1000)  # czas do gotowej odpowiedzi, bez efektu pisania
        blad = str(wynik.get("intencja") or "").startswith("blad_")
        if not blad:
            st.write_stream(pisanie(formatuj(wynik["tekst"])))
    ss.wiadomosci.append(wiadomosc_bota(wynik["tekst"], przyciski=wynik.get("przyciski"),
                                        propozycje=wynik.get("propozycje"), czlowiek=wynik.get("czlowiek"), blad=blad,
                                        karty=dane_kart(wynik.get("propozycje") or [])
                                        or dane_kart(wynik.get("gry_z_pytania") or [], informacja=True)))
    zapisz_log("rozmowy.jsonl", {"czas": teraz(), "sesja": ss.sesja, "wersja": ust["wersja"], "model": model,
                                 "uzytkownik": maskuj(wiadomosc), "chatbot": maskuj(wynik["tekst"]),
                                 "intencja": wynik.get("intencja"), "walidacja": wynik.get("walidacja"),
                                 "zrodlo": wynik.get("zrodlo"),
                                 "propozycje": wynik.get("propozycje"), "czas_ms": czas_ms,
                                 "czekano_dluzej": wynik.get("czekano_dluzej"), "interfejs": "streamlit",
                                 "serwer": "atrapa" if os.environ.get("DORADCA_API_URL") else "dostawca"})
    if wynik.get("intencja") == "prosba_o_czlowieka":
        ss.pokaz_formularz = True  # FR_007: od razu formularz, bez dodatkowych pytań
    st.rerun()

# lot okładki z karty na półkę i przewijanie do nowej wiadomości (stałe skrypty, bez danych od użytkownika)
st.html(wyglad.SKRYPT_LOTU, unsafe_allow_javascript=True)
st.html(wyglad.SKRYPT_PRZEWIJANIA, unsafe_allow_javascript=True)

if ss.pop("pokaz_formularz", False):
    formularz_czlowiek()
elif ss.pop("pokaz_polke", False):
    okno_polki()
elif ss.pop("pokaz_ustawienia", False):
    pokaz_okno_ustawien()
