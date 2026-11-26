"""Doradca gier: okno czatu w Streamlicie.

    streamlit run app.py

Silnikiem są chatbot.py i llm.py (bez zmian w logice). Klucz API wpisuje użytkownik w panelu bocznym.
Klucz jest tylko w pamięci sesji (st.session_state): nie trafia do plików, logów ani repozytorium.
"""
import base64
import hashlib
import html
import json
import os
import re
import time
import uuid
from pathlib import Path
from urllib.parse import quote

import streamlit as st

import chatbot
from dziennik import maskuj, teraz, wyczysc_stare_logi, zapisz_log

KATALOG = Path(__file__).parent
KONFIG = json.loads((KATALOG / "konfiguracja.json").read_text(encoding="utf-8"))
DOSTAWCY = KONFIG["dostawcy"]
DNI_LOGOW = int(KONFIG.get("przechowywanie_logow_dni", 30))
EMAIL = KONFIG.get("kontakt_email", "")
WERSJE_OPIS = {"A2": "A2: poprawiona (domyślna)", "A": "A: pierwsza", "B": "B: swobodna"}
MAX_ZNAKOW = 1500
MAX_MAILTO = 1200  # dłuższe linki mailto nie otwierają się w części programów pocztowych

st.set_page_config(page_title="Doradca gier", page_icon=":material/sports_esports:", layout="centered")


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
    st.session_state.stan = chatbot.nowy_stan()
    st.session_state.sesja = hashlib.sha256(sid.encode()).hexdigest()[:10]  # anonimowy identyfikator do logów
    st.session_state.wiadomosci = [wiadomosc_bota(chatbot.T["powitanie"], przyciski=chatbot.PRZYCISKI_CZAS)]
    st.session_state.oczekujaca = None
    for k in ("k_czas", "k_energia", "k_platformy", "k_nastroj"):
        st.session_state.pop(k, None)


if "stan" not in st.session_state:
    nowa_rozmowa()
ss = st.session_state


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


def _lacz(slowa, spojnik):
    return slowa[0] if len(slowa) == 1 else ", ".join(slowa[:-1]) + f" {spojnik} " + slowa[-1]


def szybki_start():
    """Kafelki wypełniają sloty od razu (bez zgadywania przez model) i wysyłają wiadomość złożoną z wyborów."""
    czas, energia = ss.get("k_czas"), ss.get("k_energia")
    platformy, nastroje = ss.get("k_platformy") or [], ss.get("k_nastroj") or []
    if not czas or not platformy:
        return
    sloty = ss.stan["sloty"]
    sloty["czas_min"] = CZAS_KAFELKI[czas][0]
    sloty["platformy"] = [PLATFORMY_KAFELKI[p][0] for p in platformy]
    if energia:
        sloty["zmeczenie"] = ENERGIA_KAFELKI[energia][0]
    if nastroje:
        sloty["nastroj"] = [NASTROJ_KAFELKI[n][0] for n in nastroje]
    zdanie = f"Mam {CZAS_KAFELKI[czas][1]}"
    if energia:
        zdanie += f" i {ENERGIA_KAFELKI[energia][1]}"
    zdanie += ", gram na " + _lacz([PLATFORMY_KAFELKI[p][1] for p in platformy], "i")
    if nastroje:
        zdanie += ". Mam ochotę na " + _lacz([NASTROJ_KAFELKI[n][1] for n in nastroje], "albo")
    ss.oczekujaca = zdanie + "."


# ---------------------------------------------------------------- karty gier
TYTUL_GRY = {g["tytul"]: g for g in chatbot.KATALOG}


def dane_kart(propozycje):
    """Zapamiętuje przy wiadomości, czemu gra pasowała w chwili polecenia (stan rozmowy później się zmienia)."""
    karty = []
    for t in propozycje:
        g = TYTUL_GRY.get(t)
        if not g:
            continue
        tyg = ss.stan["sloty"]["tygodniowo_h"]
        karty.append({"id": g["id"], "powody": chatbot.powody(g, ss.stan), "sesje": chatbot.ile_sesji(g, ss.stan),
                      "czas_min": ss.stan["sloty"]["czas_min"], "posiadana": g["id"] in ss.stan["posiadane"],
                      "tygodnie": max(1, round(g["dlugosc_glowna_h"] / tyg)) if tyg and g["dlugosc_glowna_h"] else None,
                      "tygodniowo_h": tyg})
    return karty


def nie_dla_mnie(gid):
    g = chatbot.PO_ID[gid]
    if gid not in ss.stan["odrzucone"]:
        ss.stan["odrzucone"].append(gid)
    ss.stan["ostatnie"] = [gid]  # przy „popraw propozycję” odrzucona ma być tylko ta gra, a nie wszystkie z karty
    ss.oczekujaca = f"«{g['tytul']}» nie dla mnie. Poproszę coś innego."


def liczba(x):
    return f"{x:g}".replace(".", ",")


def sesje_slowo(n):
    if n == 1:
        return "sesja"
    return "sesje" if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else "sesji"


def pokaz_karte(k, aktywna, id_wiad):
    g = chatbot.PO_ID[k["id"]]
    with st.container(border=True, key=f"karta_{id_wiad}_{g['id']}"):
        st.markdown(f"**{formatuj(g['tytul'], pogrub=False)}**")
        st.caption(f"{g['gatunek']} · {g['rok']}")
        if k["posiadana"]:
            st.badge("Masz już tę grę", icon=":material/check:", color="green")
        wiersze = [f":material/schedule: Sesja ok. {g['sesja_min']} min",
                   ":material/pause_circle: Przerwiesz w każdej chwili" if g["przerwanie"]
                   else ":material/save: Przerwa tylko w punktach zapisu"]
        if g["bez_konca"] or not g["dlugosc_glowna_h"]:
            wiersze.append(":material/all_inclusive: Bez określonego końca")
        else:
            wiersze.append(f":material/flag: Główny wątek ok. {liczba(g['dlugosc_glowna_h'])} h")
            if k.get("tygodnie"):
                wiersze.append(f":material/calendar_month: Ok. {k['tygodnie']} tyg. przy {liczba(k['tygodniowo_h'])} h tygodniowo")
            elif k.get("sesje"):
                wiersze.append(f":material/event_repeat: Ok. {k['sesje']} {sesje_slowo(k['sesje'])} po {k['czas_min']} min")
        wiersze.append(":material/devices: " + ", ".join("telefon" if p == "Mobile" else p for p in g["platformy"]))
        st.markdown("  \n".join(wiersze))
        with st.expander("Czemu to polecamy?"):
            powody = k["powody"] or ["Najlepiej pasuje do tego, co wiemy o Tobie, spośród gier z naszej bazy."]
            st.markdown("\n".join(f"- {formatuj(p, pogrub=False)}" for p in powody))
        if aktywna:
            st.button("Nie dla mnie", key=f"nie_{id_wiad}_{g['id']}", icon=":material/thumb_down:",
                      on_click=nie_dla_mnie, args=(g["id"],), use_container_width=True,
                      help=f"Odrzuć «{g['tytul']}» i poproś o inną propozycję")


def pisanie(tekst):
    """Efekt pisania na żywo. Tekst jest już sprawdzony przez walidator, więc pokazujemy tylko gotowe słowa."""
    slowa = re.split(r"(\s+)", tekst)
    przerwa = min(0.03, 1.2 / max(1, len(slowa)))
    for s in slowa:
        yield s
        time.sleep(przerwa)


STYL = """
<style>
.dg-hero{display:flex;gap:16px;align-items:center;margin:4px 0 8px}
.dg-logo{flex:none;width:56px;height:56px;border-radius:16px;display:grid;place-items:center;
  background:linear-gradient(135deg,#2F6B4F,#4E9A73);color:#fff;box-shadow:0 6px 18px rgba(47,107,79,.25)}
.dg-hero h1{font-size:1.9rem;line-height:1.15;margin:0;padding:0}
.dg-badge{display:inline-block;vertical-align:middle;margin-left:8px;font-size:.72rem;font-weight:600;letter-spacing:.02em;
  padding:3px 9px;border-radius:99px;border:1px solid rgba(80,160,120,.55);background:rgba(80,160,120,.12)}
.dg-sub{margin:4px 0 0;opacity:.85;font-size:.95rem}
@media (max-width:640px){.dg-hero{align-items:flex-start;gap:12px}.dg-logo{width:44px;height:44px;border-radius:12px}
  .dg-hero h1{font-size:1.5rem}}
/* wiadomości użytkownika po prawej stronie, jak w komunikatorach */
[data-testid="stChatMessage"]:has([class*="st-key-uzytkownik_"]){flex-direction:row-reverse;text-align:right}
/* karty gier i kafelki */
[class*="st-key-karta_"]{transition:transform .15s ease, box-shadow .15s ease}
[class*="st-key-karta_"]:hover{transform:translateY(-2px);box-shadow:0 8px 22px rgba(0,0,0,.12)}
[class*="st-key-karta_"] [data-testid="stMarkdownContainer"] p{margin-bottom:.35rem}
.st-key-szybki_start{border-radius:16px}
/* zaznaczony kafelek: kolor zwykłego tekstu (zielony tekst na ciemnym tle miał kontrast ok. 3,5:1) */
[data-testid="stBaseButton-pillsActive"],[data-testid="stBaseButton-segmented_controlActive"]{
  color:inherit !important;font-weight:600}
@media (prefers-reduced-motion: reduce){[class*="st-key-karta_"]{transition:none}
  [class*="st-key-karta_"]:hover{transform:none}}
</style>
"""

_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="white" '
        'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M6 11h4M8 9v4"/>'
        '<path d="M15 12h.01M18 10h.01"/><path d="M17.3 5H6.7a4 4 0 0 0-3.96 3.43l-.7 5.02A3 3 0 0 0 7.5 '
        '16.2L9 14.5h6l1.5 1.7a3 3 0 0 0 5.46-2.75l-.7-5.02A4 4 0 0 0 17.3 5z"/></svg>')
LOGO = f'<img alt="" width="30" height="30" src="data:image/svg+xml;base64,{base64.b64encode(_SVG.encode()).decode()}">'


def tekst_rozmowy():
    return [maskuj(f"{'Użytkownik' if m['role'] == 'user' else 'Chatbot'}: {m['content']}")
            for m in ss.stan["historia"]]


@st.dialog("Porozmawiaj z człowiekiem")
def formularz_czlowiek():
    st.write("Opisz sprawę. Zespół projektu odpowie e-mailem w ciągu 2 dni roboczych, "
             "na adres, z którego wyślesz wiadomość.")
    st.caption("To kontakt z zespołem, który tworzy chatbota, a nie wsparcie psychologiczne. "
               "W kryzysie zadzwoń do Centrum Wsparcia: 800 70 2222 (bezpłatnie, całą dobę).")
    opis = st.text_area("Opisz sprawę", max_chars=2000,
                        placeholder="np. chatbot polecił grę, której nie ma na Switchu")
    zgoda = st.checkbox("Zgadzam się na dołączenie treści tej rozmowy (e-maile i numery telefonów zostaną ukryte)")
    if st.button("Przygotuj wiadomość do zespołu", type="primary"):
        if not opis.strip():
            st.error("Opisz sprawę w jednym zdaniu.")
            return
        rozmowa = tekst_rozmowy() if zgoda else []
        zapisz_log("zgloszenia.jsonl", {"czas": teraz(), "sesja": ss.sesja, "opis": maskuj(opis.strip()),
                                        "zgoda_na_rozmowe": zgoda, "rozmowa": rozmowa, "interfejs": "streamlit"})
        tresc = maskuj(opis.strip()) + ("\n\nRozmowa z chatbotem:\n" + "\n".join(rozmowa) if rozmowa else "")
        krotka = tresc if len(tresc) <= MAX_MAILTO else tresc[:MAX_MAILTO] + "\n(rozmowa skrócona, pełna treść w oknie zgłoszenia)"
        st.success("Gotowe. Wyślij wiadomość przyciskiem poniżej. Zespół odpowie w ciągu 2 dni roboczych.")
        if "UZUPELNIJ" in EMAIL or "@" not in EMAIL:
            st.warning("Adres zespołu nie jest jeszcze uzupełniony w konfiguracji.")
        st.link_button("Otwórz e-mail do zespołu",
                       f"mailto:{EMAIL}?subject={quote('Doradca gier: zgłoszenie')}&body={quote(krotka)}")
        st.caption("Jeśli przycisk nie otwiera poczty, skopiuj treść i wyślij ją na adres: " + EMAIL)
        st.code(tresc, language=None, wrap_lines=True)
        ss.wiadomosci.append(wiadomosc_bota(
            "Twoja sprawa jest gotowa do wysłania zespołowi. Po wysłaniu e-maila odpowiedź przyjdzie w ciągu 2 dni roboczych."))


# ---------------------------------------------------------------- panel boczny
with st.sidebar:
    st.header("Ustawienia")
    nazwy = list(DOSTAWCY)
    dostawca_id = st.selectbox("Dostawca modelu", nazwy, index=nazwy.index(KONFIG["domyslny_dostawca"]),
                               format_func=lambda k: DOSTAWCY[k]["nazwa"])
    dostawca = DOSTAWCY[dostawca_id]
    klucz = st.text_input("Klucz API", type="password", key="klucz", placeholder="wklej swój klucz",
                          autocomplete="off",
                          help="Klucz jest tylko w pamięci tej sesji. Nie trafia do plików ani do logów.").strip()
    if dostawca.get("klucz_url"):
        st.markdown(f"[Skąd wziąć klucz?]({dostawca['klucz_url']}) Darmowy, bez karty płatniczej.")
    model = st.text_input("Model", value=dostawca.get("model", ""), key=f"model_{dostawca_id}").strip()
    if not model:
        st.warning("Wpisz nazwę modelu tego dostawcy.")
    wersja = st.radio("Wersja promptu", list(WERSJE_OPIS), format_func=WERSJE_OPIS.get, key="wersja")
    k1, k2 = st.columns(2)
    if k1.button("Nowa rozmowa", use_container_width=True):
        nowa_rozmowa()
        st.rerun()
    k2.button("Porozmawiaj z człowiekiem", use_container_width=True, on_click=otworz_formularz)
    with st.expander("Co chatbot o mnie wie"):
        st.write(chatbot.opis_profilu(ss.stan))
        st.caption("Te informacje są tylko w tej rozmowie. Przycisk „Nowa rozmowa” je usuwa.")
    with st.expander("Prywatność"):
        st.markdown(
            "- Rozmawiasz z programem opartym na sztucznej inteligencji.\n"
            "- Nie podawaj danych osobowych (imienia i nazwiska, adresu, telefonu).\n"
            "- Treść rozmowy trafia do dostawcy modelu (Groq) i do serwera aplikacji. "
            "Oba mogą działać poza Unią Europejską.\n"
            "- Klucz API jest tylko w pamięci tej sesji i nie trafia do logów.\n"
            f"- Logi rozmów są anonimowe, z ukrytymi e-mailami i numerami telefonów. Usuwamy je po {DNI_LOGOW} dniach.\n"
            "- Na darmowym serwerze (Streamlit Community Cloud) dysk nie jest trwały, "
            "więc logi znikają przy każdym ponownym uruchomieniu aplikacji.")
    st.caption("Projekt zaliczeniowy zespołu Jakuby. Kod przygotowano z pomocą asystenta AI (Claude).")


# ---------------------------------------------------------------- czat
st.html(STYL)
st.html(f'<div class="dg-hero"><div class="dg-logo">{LOGO}</div><div><h1>Doradca gier'
        '<span class="dg-badge">asystent AI</span></h1><p class="dg-sub">Dobieramy grę do Twojego czasu, '
        'zmęczenia i sprzętu. Polecamy tylko gry z naszej bazy.</p></div></div>')

if not klucz:
    st.info("Żeby zacząć rozmowę, wpisz swój klucz API w panelu bocznym (na telefonie otwórz go strzałką "
            "w lewym górnym rogu). Darmowy klucz Groq dostaniesz na "
            f"[console.groq.com/keys]({DOSTAWCY['groq']['klucz_url']}): zaloguj się kontem Google albo GitHub, "
            "kliknij „Create API Key” i skopiuj klucz.", icon=":material/key:")
AVATAR = {"assistant": ":material/sports_esports:", "user": ":material/person:"}
gotowy = bool(klucz and model)
start_widoczny = not any(w["rola"] == "user" for w in ss.wiadomosci)
ostatnia = len(ss.wiadomosci) - 1
for i, w in enumerate(ss.wiadomosci):
    with st.chat_message(w["rola"], avatar=AVATAR[w["rola"]]):
        if w.get("blad"):
            st.error(formatuj(w["tekst"]))
        elif w["rola"] == "user":
            with st.container(key=f"uzytkownik_{w['id']}"):
                st.markdown(formatuj(w["tekst"], pogrub=False))
        else:
            st.markdown(formatuj(w["tekst"]))
        if w.get("karty"):
            kolumny = st.columns(len(w["karty"]))
            for kol, k in zip(kolumny, w["karty"]):
                with kol:
                    pokaz_karte(k, aktywna=i == ostatnia and gotowy, id_wiad=w["id"])
        if w.get("propozycje"):
            st.caption("Jak trafne są te propozycje?")
            st.feedback("stars", key=f"ocena_{w['id']}", on_change=zapisz_ocene, args=(w,))
        if w.get("czlowiek"):
            st.button("Porozmawiaj z człowiekiem", key=f"czl_{w['id']}", on_click=otworz_formularz)
        if i == ostatnia and w.get("przyciski") and not start_widoczny:
            kp = f"szybkie_{w['id']}"
            st.pills("Szybka odpowiedź", w["przyciski"], key=kp, on_change=szybka_odpowiedz, args=(kp,),
                     label_visibility="collapsed", disabled=not gotowy)

if start_widoczny:
    with st.container(border=True, key="szybki_start"):
        st.markdown("**Szybki start** · wybierz kafelki albo napisz własnymi słowami w polu na dole")
        st.segmented_control("Ile masz czasu?", list(CZAS_KAFELKI), key="k_czas")
        st.segmented_control("Ile masz dziś energii?", list(ENERGIA_KAFELKI), key="k_energia")
        st.pills("Na czym grasz?", list(PLATFORMY_KAFELKI), selection_mode="multi", key="k_platformy")
        st.pills("Na co masz ochotę? (opcjonalnie)", list(NASTROJ_KAFELKI), selection_mode="multi", key="k_nastroj")
        brakuje = [n for n, v in (("czas", ss.get("k_czas")), ("platformę", ss.get("k_platformy"))) if not v]
        st.button("Pokaż propozycje", type="primary", icon=":material/arrow_forward:", on_click=szybki_start,
                  disabled=bool(brakuje) or not gotowy, use_container_width=True)
        if not gotowy:
            st.caption("Najpierw wpisz klucz API w panelu bocznym.")
        elif brakuje:
            st.caption("Wybierz jeszcze " + " i ".join(brakuje) + ".")

# czytnik ekranu ogłasza nową odpowiedź (region aria-live z ostatnią wiadomością chatbota)
ostatni_bot = next((w["tekst"] for w in reversed(ss.wiadomosci) if w["rola"] == "assistant"), "")
st.html(f'<div role="status" aria-live="polite" style="position:absolute;width:1px;height:1px;overflow:hidden;'
        f'clip:rect(0 0 0 0)">Doradca gier: {html.escape(ostatni_bot)}</div>')

st.caption("Rozmawiasz z programem opartym na sztucznej inteligencji. Nie podawaj danych osobowych.")

wpisana = st.chat_input("Napisz, ile masz czasu i na co masz ochotę…", max_chars=MAX_ZNAKOW, disabled=not gotowy)
wiadomosc = wpisana or ss.oczekujaca
ss.oczekujaca = None

if wiadomosc and gotowy:
    ss.wiadomosci.append({"id": uuid.uuid4().hex, "rola": "user", "tekst": wiadomosc})
    with st.chat_message("user", avatar=AVATAR["user"]):
        with st.container(key="uzytkownik_nowa"):
            st.markdown(formatuj(wiadomosc, pogrub=False))
    ust = {"url": os.environ.get("DORADCA_API_URL", dostawca["url"]), "klucz": klucz, "model": model,
           "model_nlu": dostawca.get("model_nlu", ""), "wersja": wersja if wersja in chatbot.WERSJE else "A2"}
    start = time.monotonic()
    with st.chat_message("assistant", avatar=AVATAR["assistant"]):
        with st.spinner("Doradca gier pisze…"):
            try:
                wynik = chatbot.odpowiedz(ss.stan, wiadomosc[:MAX_ZNAKOW * 2], ust)
            except Exception as e:  # aplikacja nie może się wysypać: zgłaszamy awarię w czacie
                print(f"[błąd programu] {type(e).__name__}: {e}", flush=True)
                wynik = {"tekst": chatbot.T["awaria"], "intencja": "blad_programu", "przyciski": [],
                         "propozycje": [], "czlowiek": True}
        czas_ms = round((time.monotonic() - start) * 1000)  # czas do gotowej odpowiedzi, bez efektu pisania
        blad = str(wynik.get("intencja") or "").startswith("blad_")
        if not blad:
            st.write_stream(pisanie(formatuj(wynik["tekst"])))
    ss.wiadomosci.append(wiadomosc_bota(wynik["tekst"], przyciski=wynik.get("przyciski"),
                                        propozycje=wynik.get("propozycje"), czlowiek=wynik.get("czlowiek"), blad=blad,
                                        karty=dane_kart(wynik.get("propozycje") or [])))
    zapisz_log("rozmowy.jsonl", {"czas": teraz(), "sesja": ss.sesja, "wersja": ust["wersja"], "model": model,
                                 "uzytkownik": maskuj(wiadomosc), "chatbot": maskuj(wynik["tekst"]),
                                 "intencja": wynik.get("intencja"), "walidacja": wynik.get("walidacja"),
                                 "propozycje": wynik.get("propozycje"), "czas_ms": czas_ms, "interfejs": "streamlit"})
    if wynik.get("intencja") == "prosba_o_czlowieka":
        ss.pokaz_formularz = True  # FR_007: od razu formularz, bez dodatkowych pytań
    st.rerun()

if ss.pop("pokaz_formularz", False):
    formularz_czlowiek()
