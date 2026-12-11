"""Fałszywy serwer zgodny z API OpenAI (/chat/completions) do testów bez prawdziwego klucza.

    python testy/falszywy_serwer.py [--port 8765] [--tryb ok]

Potem aplikację uruchamia się z adresem tego serwera:
    DORADCA_API_URL=http://127.0.0.1:8765 streamlit run app.py

Tryby (--tryb albo zmienna FALSZYWY_TRYB):
- ok          poprawne odpowiedzi,
- zly_tytul   pierwsza odpowiedź poleca grę spoza katalogu, poprawka jest dobra,
- zawsze_zly  każda odpowiedź poleca grę spoza katalogu (włącza odpowiedź awaryjną),
- awaria      HTTP 500,
- limit_raz   pierwsze zapytanie dostaje HTTP 429 z czekaniem 1 s, potem ok,
- limit_dlugi HTTP 429 z czekaniem 5 minut,
- wolno       odpowiedź modelu (nie rozpoznanie) po 15 s: okno ma po 10 s pokazać „Jeszcze chwilę…”,
- zawieszony  każda odpowiedź po 60 s: po 45 s ma się pojawić komunikat o awarii,
- za_duze_raz HTTP 413 tylko przy pierwszym zapytaniu o odpowiedź (sprawdza ponowienie z krótszym zapytaniem, INNE-6),
- internet_za_duzo  HTTP 413 tylko przy wyszukiwaniu w internecie (chatbot ma odpowiedzieć bez niego),
- wiedza_odmowa     model odmawia odpowiedzi na pytanie niezwiązane z grami,
- brak_danych       model odpowiada, że dane z bazy nie wystarczą (chatbot ma poszukać w internecie),
- za_duze     HTTP 413 „Request too large” (zapytanie przekracza limit tokenów na minutę).
Klucz „zly” zawsze dostaje HTTP 401. --opoznienie 2 udaje wolny model (np. do sprawdzenia animacji „pisze”).
Odpowiedzi są proste i oparte na słowach kluczowych. To nie jest model językowy, tylko atrapa do testów.
"""
import argparse
import json
import os
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TRYB = {"tryb": os.environ.get("FALSZYWY_TRYB", "ok"), "zapytania": 0, "opoznienie": 0.0}
_BLOKADA = threading.Lock()


# co „rozpoznaje” atrapa większego modelu: słowo z opisu → tytuł
OPISANE_GRY = {"ciri": "The Witcher 3: Wild Hunt", "jaskier": "The Witcher 3: Wild Hunt", "kurier": "Death Stranding",
               "pisarz": "Alan Wake", "guild wars": "Guild Wars 2"}


def nlu(wiadomosc):
    w = wiadomosc.lower()
    sloty = {"czas_min": None, "tygodniowo_h": None, "zmeczenie": None, "nastroj": [], "gatunki": [], "platformy": [],
             "posiadane_gry": [], "lubiane_gry": [], "odrzucone_gry": [], "z_kims": None, "liczba_osob": None, "poczatkujacy": None}
    wynik = {"intencja": "polec_gre", "pewnosc": 0.9, "druga_intencja": None, "pewnosc_druga": 0.0,
             "frustracja": False, "sygnaly_problemu": False, "sloty": sloty, "zapytana_gra": None, "pojecie": None}
    if "xyzzy" in w:
        return None  # wiadomość niezrozumiała: zły JSON
    if "niejasne" in w:  # FR_001: niska pewność
        wynik["pewnosc"] = 0.4
    if m := re.fullmatch(r"a (\w+)\?", w):  # FR_002: dwie sprawy prawie po równo
        wynik.update(intencja="pytanie_o_gre", zapytana_gra=m.group(1), pewnosc=0.55,
                     druga_intencja="popraw_propozycje", pewnosc_druga=0.5)
        return wynik
    if re.fullmatch(r"(tak|jasne|pewnie|może być)[!. ]*", w):
        wynik["intencja"] = "potwierdzenie"
        return wynik
    if re.fullmatch(r"(nie|raczej nie|niekoniecznie)[!. ]*", w):
        wynik["intencja"] = "zaprzeczenie"
        return wynik
    if re.search(r"czy (rozmawiam|piszę) z (człowiekiem|botem|ai)", w):
        wynik["intencja"] = "czy_czlowiek"
    elif re.search(r"człowiek|konsultant|zespoł", w):
        wynik["intencja"] = "prosba_o_czlowieka"
    elif re.search(r"dzięk|dziek", w):
        wynik["intencja"] = "podziekowanie"
    elif re.search(r"pogod|przepis|kurs walut", w):
        wynik["intencja"] = "poza_zakresem"
    elif re.search(r"do rana|nie umiem odpuścić", w):
        wynik["intencja"] = "problem_z_graniem"
    elif re.search(r"co to (jest|znaczy)|co znaczy", w):
        wynik["intencja"], wynik["pojecie"] = "wyjasnij_pojecie", w.split()[-1].strip("?")
    elif re.search(r"kim jest|o co chodzi w fabule|jak zdobyć|campi", w):  # fabuła, świat, mechaniki, porady
        m = re.search(r"\bwe? ([A-ZŻŹĆŁŚ]\w+)", wiadomosc)
        wynik.update(intencja="wiedza_o_grze", zapytana_gra=m.group(1) if m else None)
    elif "jaskier" in w or "guild wars" in w:  # mniejszy model nie zaznaczył, że to opis gry (błąd z 10.12.2026)
        wynik.update(intencja="pytanie_o_gre", zapytana_gra=None, gra_z_opisu=False)
    elif "szukać diamentów" in w:  # porada uznana za zwykłe pytanie o grę z bazy (błąd z 10.12.2026)
        wynik.update(intencja="pytanie_o_gre", zapytana_gra="Minecraft")
    elif "gra z ciri" in w:  # gra opisana bez tytułu, która jest w bazie
        wynik.update(intencja="pytanie_o_gre", zapytana_gra="The Witcher 3: Wild Hunt", gra_z_opisu=True)
    elif "gra z pisarzem" in w:  # opis gry spoza bazy
        wynik.update(intencja="pytanie_o_gre", zapytana_gra="Alan Wake", gra_z_opisu=True)
    elif "gra z gadającym tosterem" in w:  # opis, którego model nie rozpoznał
        wynik.update(intencja="pytanie_o_gre", zapytana_gra=None, gra_z_opisu=True)
    elif m := re.search(r"ile trwa (.+?)\??$", w):
        wynik["intencja"], wynik["zapytana_gra"] = "pytanie_o_gre", m.group(1)
    elif re.fullmatch(r"(cześć|hej|siema|dzień dobry)[!. ]*", w):
        wynik["intencja"] = "powitanie"
    elif re.search(r"coś innego|nie to|inne gry|spokojniejsz|krótsz", w):
        wynik["intencja"] = "popraw_propozycje"
    if "pół godziny" in w:
        sloty["czas_min"] = 30
    elif "godzin" in w:
        sloty["czas_min"] = 60
    elif "wieczór" in w:
        sloty["czas_min"] = 180
    if re.search(r"znajom|kilku osób|grup|multiplayer", w):
        sloty["z_kims"] = True
    elif re.search(r"z dziewczyną|z chłopakiem|we dwoje|z bratem|z siostrą", w):
        sloty["z_kims"], sloty["liczba_osob"] = True, 2
    if "zmęczon" in w:
        sloty["zmeczenie"] = "wysokie"
    if "odpręż" in w:
        sloty["nastroj"].append("odprezenie")
    if "wciąg" in w:
        sloty["nastroj"].append("wciagniecie")
    for rdzen, gat in (("fabuł", "fabularna"), ("fabularn", "fabularna"), ("zręcznościow", "zrecznosciowa"),
                       ("logiczn", "logiczna"), ("strategi", "strategiczna"), ("horror", "horror")):
        if rdzen in w and gat not in sloty["gatunki"]:
            sloty["gatunki"].append(gat)
    for slowo, p in (("pc", "PC"), ("steam", "PC"), ("switch", "Switch"), ("switchu", "Switch"), ("ps5", "PlayStation"),
                     ("playstation", "PlayStation"), ("xbox", "Xbox"), ("telefon", "Mobile"), ("mobile", "Mobile")):
        if re.search(rf"\b{slowo}\b", w) and p not in sloty["platformy"]:
            sloty["platformy"].append(p)
    return wynik


def odpowiedz_modelu(system, zly):
    tytuly = re.findall(r"^«([^»]+)»", system, re.MULTILINE)
    if zly:
        return "Polecamy «Gra Której Nie Ma W Katalogu», bo świetnie pasuje do wieczoru."
    if not tytuly:  # np. wyjaśnienie pojęcia: odpowiedź bez tytułów
        return "To pojęcie z gier oznacza rozgrywkę podzieloną na krótkie podejścia. Chętnie dobierzemy też grę."
    if len(tytuly) == 1:
        return f"«{tytuly[0]}» to gra z naszej bazy. Więcej szczegółów podajemy w opisie powyżej."
    return (f"Polecamy «{tytuly[0]}», bo da się ją przerwać w dowolnym momencie. "
            f"Druga propozycja to «{tytuly[1]}». Która bardziej Ci odpowiada?")


class Obsluga(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _wyslij(self, kod, dane):
        b = json.dumps(dane, ensure_ascii=False).encode("utf-8")
        self.send_response(kod)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):  # lista modeli: używana do sprawdzenia klucza w oknie ustawień
        if not self.path.endswith("/models"):
            return self._wyslij(404, {"error": {"message": "not found"}})
        if self.headers.get("Authorization", "") == "Bearer zly":
            return self._wyslij(401, {"error": {"message": "Invalid API Key"}})
        self._wyslij(200, {"data": [{"id": "openai/gpt-oss-120b"}, {"id": "openai/gpt-oss-20b"}]})

    def do_POST(self):
        if not self.path.endswith("/chat/completions"):
            return self._wyslij(404, {"error": {"message": "not found"}})
        if self.headers.get("Authorization", "") == "Bearer zly":
            return self._wyslij(401, {"error": {"message": "Invalid API Key"}})
        d = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))).decode("utf-8"))
        time.sleep(TRYB["opoznienie"])  # udawany czas myślenia modelu
        if TRYB["tryb"] == "zawieszony":
            time.sleep(60)
        elif TRYB["tryb"] == "wolno" and not d.get("response_format"):
            time.sleep(15)
        with _BLOKADA:
            TRYB["zapytania"] += 1
            nr, tryb = TRYB["zapytania"], TRYB["tryb"]
        if tryb == "awaria":
            return self._wyslij(500, {"error": {"message": "internal error"}})
        if tryb == "za_duze_raz" and not d.get("response_format") and not TRYB.get("za_duze_bylo"):
            TRYB["za_duze_bylo"] = True
            TRYB["dlugosci"] = TRYB.get("dlugosci", []) + [len(json.dumps(d))]
            return self._wyslij(413, {"error": {"message": "Request too large for model on tokens per minute (TPM): "
                                                           "Limit 8000, Requested 8558, please reduce your message size."}})
        if tryb == "za_duze_raz" and not d.get("response_format"):
            TRYB["dlugosci"] = TRYB.get("dlugosci", []) + [len(json.dumps(d))]
        if tryb == "za_duze":
            return self._wyslij(413, {"error": {"message": "Request too large for model on tokens per minute (TPM): "
                                                           "Limit 8000, Requested 8558, please reduce your message size."}})
        if tryb == "limit_dlugi" or (tryb == "limit_raz" and nr == 1):
            czekaj = "5m0s" if tryb == "limit_dlugi" else "1s"
            return self._wyslij(429, {"error": {"message": f"Rate limit reached. Please try again in {czekaj}."}})
        wiad = d.get("messages") or []
        system = wiad[0]["content"] if wiad and wiad[0]["role"] == "system" else ""
        if d.get("model", "").startswith("gemini"):  # udawany Gemini: pytania o fabułę, świat i porady
            TRYB["gemini"] = d
            if tryb == "gemini_odmowa":
                tekst = "W tym nie pomożemy."
            elif tryb == "gemini_poradnik":
                tekst = "Poradników do gier nie podajemy."
            else:
                tekst = ("**Odpowiedź atrapy Gemini**: w «Minecraft» to pytanie dotyczy świata gry. "
                         "To tylko tekst testowy, bez prawdziwej wiedzy o grze.")
            return self._wyslij(200, {"choices": [{"message": {"role": "assistant", "content": tekst}}]})
        if "odpowiadasz na pytanie o gry wideo" in system:  # pytanie, na które nie odpowie baza
            TRYB["wiedza"] = TRYB.get("wiedza", []) + [d]
            if d.get("tools"):  # wyszukiwanie w internecie (browser_search w Groqu)
                if tryb == "internet_za_duzo":
                    return self._wyslij(413, {"error": {"message": "Request too large: Limit 8000, Requested 33128"}})
                return self._wyslij(200, {"choices": [{"message": {
                    "role": "assistant",
                    "content": "**Odpowiedź atrapy** z internetu【2†L6-L10】, zob. [tutaj](https://zla.example/x) "
                               "i https://zla.example/y . To tylko tekst testowy.",
                    "executed_tools": [{"type": "browser_search", "output": "L1: https://www.przyklad.pl/poradnik_(gra)",
                                        "search_results": {"results": [
                                            {"title": "Wyszukiwarka", "url": "https://exa.ai/search?q=gra"},
                                            {"title": "A", "url": "https://wiki.example.org/wiki/Strona_gry"},
                                            {"title": "B", "url": "https://wiki.example.org/inna"}]}}]}}]})
            tekst = "W tym nie pomożemy." if tryb == "wiedza_odmowa" else "Odpowiedź atrapy z wiedzy modelu."
            return self._wyslij(200, {"choices": [{"message": {"role": "assistant", "content": tekst}}]})
        if system.startswith("Rozpoznajesz grę"):  # gra opisana bez tytułu: lista gier z bazy w instrukcji
            w = re.search(r"<wiadomosc>(.*?)</wiadomosc>", wiad[-1]["content"], re.DOTALL).group(1).lower()
            tytul = next((t for slowo, t in OPISANE_GRY.items() if slowo in w), None)
            return self._wyslij(200, {"choices": [{"message": {"role": "assistant", "content": json.dumps(
                {"tytul": tytul, "skad": "opis"}, ensure_ascii=False)}}]})
        if d.get("response_format"):  # rozpoznawanie intencji
            m = re.search(r"<wiadomosc>(.*?)</wiadomosc>", wiad[-1]["content"], re.DOTALL)
            wynik = nlu(m.group(1) if m else "")
            tekst = json.dumps(wynik, ensure_ascii=False) if wynik else "nie wiem"
        else:
            poprawka = "Popraw odpowiedź" in (wiad[-1].get("content") or "")
            zly = tryb == "zawsze_zly" or (tryb == "zly_tytul" and not poprawka)
            tekst = "BRAK DANYCH" if tryb == "brak_danych" else odpowiedz_modelu(system, zly)
        self._wyslij(200, {"choices": [{"message": {"role": "assistant", "content": tekst}}]})


def main():
    p = argparse.ArgumentParser(description="Fałszywy serwer modelu do testów")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--tryb", default=TRYB["tryb"],
                   choices=["ok", "gemini_odmowa", "gemini_poradnik", "internet_za_duzo", "wiedza_odmowa", "brak_danych", "zly_tytul", "zawsze_zly", "awaria", "limit_raz", "limit_dlugi", "wolno", "zawieszony", "za_duze", "za_duze_raz"])
    p.add_argument("--opoznienie", type=float, default=0.0, help="sekundy czekania przed każdą odpowiedzią")
    a = p.parse_args()
    TRYB["tryb"], TRYB["opoznienie"] = a.tryb, a.opoznienie
    print(f"Fałszywy serwer modelu: http://127.0.0.1:{a.port} (tryb {a.tryb})", flush=True)
    ThreadingHTTPServer(("127.0.0.1", a.port), Obsluga).serve_forever()


if __name__ == "__main__":
    main()
