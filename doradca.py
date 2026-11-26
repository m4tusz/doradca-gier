"""Doradca gier: uruchomienie.

    python doradca.py

Otwiera okno czatu w przeglądarce (http://127.0.0.1:8501). Nie wymaga instalowania bibliotek.
Klucz API wpisuje się w oknie czatu. Program go nie zapisuje: trafia tylko do zapytania do dostawcy modelu.
"""
import argparse
import hashlib
import json
import os
import re
import threading
import time
import uuid
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import chatbot

KATALOG = Path(__file__).parent
KONFIG = json.loads((KATALOG / "konfiguracja.json").read_text(encoding="utf-8"))
LOGI = KATALOG / "logi"
SESJE, BLOKADA = {}, threading.Lock()


def maskuj(tekst):
    """Usuwa dane osobowe z zapisów rozmów (wymóg RODO przy testach)."""
    tekst = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "[e-mail]", tekst)
    tekst = re.sub(r"(?<!\d)(\+?\d[\d \-]{7,}\d)(?!\d)", "[numer]", tekst)
    return tekst


def zapisz_log(plik, wpis):
    LOGI.mkdir(exist_ok=True)
    with open(LOGI / plik, "a", encoding="utf-8") as f:
        f.write(json.dumps(wpis, ensure_ascii=False) + "\n")


def wyczysc_stare_logi(dni):
    """Usuwa z logów wpisy starsze niż `dni` dni (wymaganie NFR-SEC: ograniczony czas przechowywania rozmów)."""
    if not LOGI.exists():
        return 0
    granica = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(time.time() - dni * 86400))
    usuniete = 0
    for plik in LOGI.glob("*.jsonl"):
        zostaja = []
        for linia in plik.read_text(encoding="utf-8").splitlines():
            try:
                stary = json.loads(linia).get("czas", granica) < granica
            except (ValueError, AttributeError):
                stary = False
            if stary:
                usuniete += 1
            else:
                zostaja.append(linia)
        plik.write_text("".join(l + "\n" for l in zostaja), encoding="utf-8")
    return usuniete


def sesja(sid):
    with BLOKADA:
        if sid not in SESJE:
            SESJE[sid] = {"stan": chatbot.nowy_stan(), "czas": time.time()}
        SESJE[sid]["czas"] = time.time()
        return SESJE[sid]


class Obsluga(BaseHTTPRequestHandler):
    def log_message(self, *a):  # bez zaśmiecania terminala
        pass

    def _wyslij(self, kod, tresc, typ="application/json; charset=utf-8"):
        dane = tresc if isinstance(tresc, bytes) else json.dumps(tresc, ensure_ascii=False).encode("utf-8")
        self.send_response(kod)
        self.send_header("Content-Type", typ)
        self.send_header("Content-Length", str(len(dane)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(dane)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            return self._wyslij(200, (KATALOG / "static" / "index.html").read_bytes(), "text/html; charset=utf-8")
        if self.path == "/api/konfiguracja":
            dostawcy = {k: {"nazwa": v["nazwa"], "model": v["model"], "klucz_url": v.get("klucz_url", "")}
                        for k, v in KONFIG["dostawcy"].items()}
            return self._wyslij(200, {"dostawcy": dostawcy, "domyslny": KONFIG["domyslny_dostawca"],
                                      "powitanie": chatbot.T["powitanie"], "przyciski": chatbot.PRZYCISKI_CZAS})
        self._wyslij(404, {"blad": "nie ma takiej strony"})

    def do_POST(self):
        try:
            dl = int(self.headers.get("Content-Length", 0))
            d = json.loads(self.rfile.read(min(dl, 20000)).decode("utf-8") or "{}")
        except (ValueError, json.JSONDecodeError):
            return self._wyslij(400, {"blad": "zły format zapytania"})
        sid = str(d.get("sesja") or uuid.uuid4())[:64]
        anon = hashlib.sha256(sid.encode()).hexdigest()[:10]
        if self.path == "/api/czat":
            dostawca = KONFIG["dostawcy"].get(d.get("dostawca"), KONFIG["dostawcy"][KONFIG["domyslny_dostawca"]])
            ust = {"url": os.environ.get("DORADCA_API_URL", dostawca["url"]), "klucz": str(d.get("klucz") or "").strip(),
                   "model": str(d.get("model") or dostawca["model"]).strip(), "model_nlu": dostawca.get("model_nlu", ""),
                   "wersja": d.get("wersja") if d.get("wersja") in ("A", "A2", "B") else "A2"}
            s = sesja(sid)
            start = time.monotonic()
            try:
                with BLOKADA:
                    wynik = chatbot.odpowiedz(s["stan"], str(d.get("wiadomosc") or "")[:3000], ust)
            except Exception as e:  # program nie może się wysypać: zgłaszamy awarię w czacie
                print(f"[błąd programu] {type(e).__name__}: {e}", flush=True)
                wynik = {"tekst": chatbot.T["awaria"], "intencja": "blad_programu", "przyciski": [], "propozycje": [],
                         "czlowiek": True, "profil": chatbot.opis_profilu(s["stan"])}
            zapisz_log("rozmowy.jsonl", {"czas": time.strftime("%Y-%m-%d %H:%M:%S"), "sesja": anon, "wersja": ust["wersja"],
                                         "model": ust["model"], "uzytkownik": maskuj(str(d.get("wiadomosc") or "")),
                                         "chatbot": maskuj(wynik["tekst"]), "intencja": wynik["intencja"],
                                         "walidacja": wynik.get("walidacja"), "propozycje": wynik.get("propozycje"),
                                         "czas_ms": round((time.monotonic() - start) * 1000)})
            return self._wyslij(200, wynik)
        if self.path == "/api/nowa":
            with BLOKADA:
                SESJE.pop(sid, None)
            return self._wyslij(200, {"ok": True})
        if self.path == "/api/ocena":
            ocena = d.get("ocena")
            if ocena not in (1, 2, 3, 4, 5):
                return self._wyslij(400, {"blad": "ocena musi być od 1 do 5"})
            zapisz_log("oceny.jsonl", {"czas": time.strftime("%Y-%m-%d %H:%M:%S"), "sesja": anon, "ocena": ocena,
                                       "propozycje": d.get("propozycje") or []})
            return self._wyslij(200, {"ok": True})
        if self.path == "/api/czlowiek":
            opis = str(d.get("opis") or "").strip()[:2000]
            if not opis:
                return self._wyslij(400, {"blad": "Opisz sprawę w jednym zdaniu."})
            zgoda = bool(d.get("zgoda"))
            historia = sesja(sid)["stan"]["historia"] if zgoda else []
            zgl = {"czas": time.strftime("%Y-%m-%d %H:%M:%S"), "sesja": anon, "opis": opis,
                   "kontakt": str(d.get("kontakt") or "").strip()[:200], "zgoda_na_rozmowe": zgoda,
                   "rozmowa": [maskuj(f"{'Użytkownik' if m['role'] == 'user' else 'Chatbot'}: {m['content']}") for m in historia]}
            zapisz_log("zgloszenia.jsonl", zgl)
            return self._wyslij(200, {"ok": True, "email": KONFIG["kontakt_email"], "zgloszenie": zgl})
        self._wyslij(404, {"blad": "nie ma takiej ścieżki"})


def main():
    p = argparse.ArgumentParser(description="Doradca gier: lokalny serwer czatu")
    p.add_argument("--port", type=int, default=KONFIG.get("port", 8501))
    p.add_argument("--bez-przegladarki", action="store_true", help="nie otwieraj przeglądarki automatycznie")
    a = p.parse_args()
    dni = int(KONFIG.get("przechowywanie_logow_dni", 30))
    usuniete = wyczysc_stare_logi(dni)
    if usuniete:
        print(f"Usunięto {usuniete} wpisów z logów starszych niż {dni} dni.")
    serwer = ThreadingHTTPServer(("127.0.0.1", a.port), Obsluga)
    adres = f"http://127.0.0.1:{a.port}"
    print(f"Doradca gier działa: {adres}  (zatrzymanie: Ctrl+C)")
    if not a.bez_przegladarki:
        threading.Timer(0.8, lambda: webbrowser.open(adres)).start()
    try:
        serwer.serve_forever()
    except KeyboardInterrupt:
        print("\nZatrzymano.")


if __name__ == "__main__":
    main()
