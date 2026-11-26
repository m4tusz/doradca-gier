"""Doradca gier: okno czatu w Streamlicie.

    streamlit run app.py

Silnikiem są chatbot.py i llm.py (bez zmian w logice). Klucz API wpisuje użytkownik w panelu bocznym.
Klucz jest tylko w pamięci sesji (st.session_state): nie trafia do plików, logów ani repozytorium.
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
            "blad": bool(kw.get("blad"))}


def nowa_rozmowa():
    sid = uuid.uuid4().hex
    st.session_state.stan = chatbot.nowy_stan()
    st.session_state.sesja = hashlib.sha256(sid.encode()).hexdigest()[:10]  # anonimowy identyfikator do logów
    st.session_state.wiadomosci = [wiadomosc_bota(chatbot.T["powitanie"], przyciski=chatbot.PRZYCISKI_CZAS)]
    st.session_state.oczekujaca = None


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
st.title("Doradca gier")
st.caption("Asystent AI, który dobiera grę do Twojego czasu, nastroju i sprzętu.")

gotowy = bool(klucz and model)
ostatnia = len(ss.wiadomosci) - 1
for i, w in enumerate(ss.wiadomosci):
    with st.chat_message(w["rola"]):
        if w.get("blad"):
            st.error(formatuj(w["tekst"]))
        else:
            st.markdown(formatuj(w["tekst"], pogrub=w["rola"] == "assistant"))
        if w.get("propozycje"):
            st.caption("Jak trafna jest ta propozycja?")
            st.feedback("stars", key=f"ocena_{w['id']}", on_change=zapisz_ocene, args=(w,))
        if w.get("czlowiek"):
            st.button("Porozmawiaj z człowiekiem", key=f"czl_{w['id']}", on_click=otworz_formularz)
        if i == ostatnia and w.get("przyciski"):
            kp = f"szybkie_{w['id']}"
            st.pills("Szybka odpowiedź", w["przyciski"], key=kp, on_change=szybka_odpowiedz, args=(kp,),
                     label_visibility="collapsed", disabled=not gotowy)

# czytnik ekranu ogłasza nową odpowiedź (region aria-live z ostatnią wiadomością chatbota)
ostatni_bot = next((w["tekst"] for w in reversed(ss.wiadomosci) if w["rola"] == "assistant"), "")
st.html(f'<div role="status" aria-live="polite" style="position:absolute;width:1px;height:1px;overflow:hidden;'
        f'clip:rect(0 0 0 0)">Doradca gier: {html.escape(ostatni_bot)}</div>')

if not klucz:
    st.info("Żeby zacząć rozmowę, wpisz swój klucz API w panelu bocznym (na telefonie otwórz go strzałką "
            "w lewym górnym rogu). Darmowy klucz Groq dostaniesz na "
            f"[console.groq.com/keys]({DOSTAWCY['groq']['klucz_url']}): zaloguj się kontem Google albo GitHub, "
            "kliknij „Create API Key” i skopiuj klucz.")
st.caption("Rozmawiasz z programem opartym na sztucznej inteligencji. Nie podawaj danych osobowych.")

wpisana = st.chat_input("Napisz, ile masz czasu i na co masz ochotę…", max_chars=MAX_ZNAKOW, disabled=not gotowy)
wiadomosc = wpisana or ss.oczekujaca
ss.oczekujaca = None

if wiadomosc and gotowy:
    ss.wiadomosci.append({"id": uuid.uuid4().hex, "rola": "user", "tekst": wiadomosc})
    with st.chat_message("user"):
        st.markdown(formatuj(wiadomosc, pogrub=False))
    ust = {"url": os.environ.get("DORADCA_API_URL", dostawca["url"]), "klucz": klucz, "model": model,
           "model_nlu": dostawca.get("model_nlu", ""), "wersja": wersja if wersja in chatbot.WERSJE else "A2"}
    start = time.monotonic()
    with st.chat_message("assistant"):
        with st.spinner("Doradca gier pisze…"):
            try:
                wynik = chatbot.odpowiedz(ss.stan, wiadomosc[:MAX_ZNAKOW * 2], ust)
            except Exception as e:  # aplikacja nie może się wysypać: zgłaszamy awarię w czacie
                print(f"[błąd programu] {type(e).__name__}: {e}", flush=True)
                wynik = {"tekst": chatbot.T["awaria"], "intencja": "blad_programu", "przyciski": [],
                         "propozycje": [], "czlowiek": True}
    czas_ms = round((time.monotonic() - start) * 1000)
    blad = str(wynik.get("intencja") or "").startswith("blad_")
    ss.wiadomosci.append(wiadomosc_bota(wynik["tekst"], przyciski=wynik.get("przyciski"),
                                        propozycje=wynik.get("propozycje"), czlowiek=wynik.get("czlowiek"), blad=blad))
    zapisz_log("rozmowy.jsonl", {"czas": teraz(), "sesja": ss.sesja, "wersja": ust["wersja"], "model": model,
                                 "uzytkownik": maskuj(wiadomosc), "chatbot": maskuj(wynik["tekst"]),
                                 "intencja": wynik.get("intencja"), "walidacja": wynik.get("walidacja"),
                                 "propozycje": wynik.get("propozycje"), "czas_ms": czas_ms, "interfejs": "streamlit"})
    if wynik.get("intencja") == "prosba_o_czlowieka":
        ss.pokaz_formularz = True  # FR_007: od razu formularz, bez dodatkowych pytań
    st.rerun()

if ss.pop("pokaz_formularz", False):
    formularz_czlowiek()
