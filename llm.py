"""Połączenie z modelem językowym przez API zgodne z OpenAI (Groq, OpenRouter i inne).

Używa tylko biblioteki standardowej Pythona, więc nie trzeba niczego instalować.
Klucz API przychodzi z okna czatu przy każdym zapytaniu i nigdzie nie jest zapisywany.
"""
import json
import os
import re
import socket
import time
import urllib.error
import urllib.request


class LLMError(Exception):
    """Błąd wywołania modelu. Pole `rodzaj` mówi, jaki komunikat pokazać użytkownikowi."""

    def __init__(self, rodzaj, szczegoly="", czekaj=None):
        super().__init__(f"{rodzaj}: {szczegoly}")
        self.rodzaj = rodzaj  # klucz | limit | czas | polaczenie | pusta | http
        self.szczegoly = szczegoly
        self.czekaj = czekaj  # przy limicie: ile sekund trzeba odczekać (jeśli dostawca to podał)


def sekundy_czekania(opis, naglowki=None):
    """Czas oczekiwania z komunikatu limitu, np. „try again in 1h2m3.5s” albo z nagłówka retry-after."""
    m = re.search(r"try again in ((?:[\d.]+(?:ms|h|m|s))+)", opis or "")
    if m:
        mnoznik = {"h": 3600, "m": 60, "s": 1, "ms": 0.001}
        return sum(float(v) * mnoznik[j] for v, j in re.findall(r"([\d.]+)(ms|h|m|s)", m.group(1)))
    try:
        return float((naglowki or {}).get("retry-after"))
    except (TypeError, ValueError):
        return None


def czat(url, klucz, model, wiadomosci, temperatura=0.4, max_tokenow=700, tryb_json=False, limit_czasu=40, ponow=True,
         termin=None, narzedzia=None, szczegoly=None):
    """Wysyła rozmowę do modelu i zwraca tekst odpowiedzi.

    termin: chwila (time.monotonic()), do której musi przyjść odpowiedź; budżet całej wiadomości to 45 s (US_020).
    Przy przekroczeniu limitu zapytań czeka tyle, ile poda dostawca (najwyżej 25 s i tylko w budżecie), i ponawia raz.
    Dłuższy limit: od razu LLMError("limit") z czasem oczekiwania, bez czekania.
    narzedzia: narzędzia wbudowane dostawcy, np. [{"type": "browser_search"}] w Groqu (wyszukiwanie w internecie po
    stronie serwera). szczegoly: słownik, do którego trafia cała wiadomość modelu (np. lista przejrzanych stron).
    """
    if termin is not None:
        zostalo = termin - time.monotonic()
        if zostalo < 1:
            raise LLMError("czas", "wyczerpany budżet czasu na odpowiedź")
        limit_czasu = min(limit_czasu, zostalo)
    klucz = "".join(str(klucz or "").split())  # usuwa spacje i znaki nowej linii wklejone ze schowka
    if not klucz:
        raise LLMError("klucz", "brak klucza")
    if not klucz.isascii():
        raise LLMError("klucz", "klucz zawiera niedozwolone znaki (np. polskie litery albo cudzysłowy)")
    tresc = {"model": model, "messages": wiadomosci, "temperature": temperatura}
    if model.startswith("openai/gpt-oss"):
        # modele gpt-oss najpierw „myślą”, a tokeny myślenia też liczą się do limitu
        tresc["reasoning_effort"] = "low"
        tresc["max_completion_tokens"] = max_tokenow + 600
    elif model.startswith("gemini"):
        # Gemini też najpierw „myśli”; zapas tokenów, żeby myślenie nie zjadło odpowiedzi
        tresc["reasoning_effort"] = "low"
        tresc["max_tokens"] = max_tokenow + 1000
    else:
        tresc["max_tokens"] = max_tokenow
    if narzedzia:
        tresc["tools"], tresc["tool_choice"] = narzedzia, "required"
    if tryb_json:
        tresc["response_format"] = {"type": "json_object"}
    zapytanie = urllib.request.Request(
        url.rstrip("/") + "/chat/completions",
        data=json.dumps(tresc).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {klucz}",
            "Content-Type": "application/json",
            "User-Agent": "DoradcaGier/1.0",
            "X-Title": "Doradca gier",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(zapytanie, timeout=limit_czasu) as odp:
            dane = json.loads(odp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        opis = e.read()[:300].decode("utf-8", "replace")
        if e.code in (401, 403) or (e.code == 400 and "API_KEY_INVALID" in opis):
            raise LLMError("klucz", opis)
        if e.code == 429:
            czekaj = sekundy_czekania(opis, e.headers)
            miesci_sie = termin is None or time.monotonic() + (czekaj or 0) + 2 < termin
            if ponow and czekaj is not None and czekaj <= 25 and miesci_sie:
                time.sleep(czekaj + 0.5)
                return czat(url, klucz, model, wiadomosci, temperatura, max_tokenow, tryb_json, limit_czasu, ponow=False,
                            termin=termin, narzedzia=narzedzia, szczegoly=szczegoly)
            raise LLMError("limit", opis, czekaj=czekaj)
        if e.code == 413:
            # zapytanie większe niż limit tokenów na minutę: ponowienie tej samej treści nic nie da,
            # więc chatbot ponawia z krótszą historią i mniejszą liczbą gier (INNE-6)
            raise LLMError("za_duze", opis)
        if e.code == 400 and tryb_json and "response_format" in opis:
            # niektóre modele nie obsługują trybu JSON: próbujemy bez niego
            return czat(url, klucz, model, wiadomosci, temperatura, max_tokenow, False, limit_czasu, ponow, termin=termin)
        raise LLMError("http", f"{e.code} {opis}")
    except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError) as e:
        if termin is not None and time.monotonic() >= termin - 1:
            raise LLMError("czas", f"brak odpowiedzi w budżecie czasu: {e}")
        raise LLMError("polaczenie", str(e))
    except Exception as e:  # każdy inny błąd połączenia: komunikat zamiast awarii programu
        raise LLMError("polaczenie", f"{type(e).__name__}: {e}")
    try:
        tekst = dane["choices"][0]["message"].get("content") or ""
        if szczegoly is not None:
            szczegoly.update(dane["choices"][0]["message"], finish_reason=dane["choices"][0].get("finish_reason"))
    except (KeyError, IndexError, TypeError):
        raise LLMError("pusta", str(dane)[:200])
    if not tekst.strip():
        raise LLMError("pusta", "model zwrócił pustą odpowiedź")
    # modele wstawiają wąskie i twarde spacje oraz łącznik bez dzielenia: w oknie słowa wyglądają na sklejone („W Minecraft”)
    return re.sub("[\u00a0\u2000-\u200a\u202f]", " ", tekst).replace("\u2011", "-").strip()


def sprawdz_klucz(url, klucz, limit_czasu=15):
    """Sprawdza klucz zapytaniem o listę modeli (nie zużywa tokenów). Zwraca True albo zgłasza LLMError."""
    klucz = "".join(str(klucz or "").split())
    if not klucz:
        raise LLMError("klucz", "brak klucza")
    if not klucz.isascii():
        raise LLMError("klucz", "klucz zawiera niedozwolone znaki (np. polskie litery albo cudzysłowy)")
    zapytanie = urllib.request.Request(url.rstrip("/") + "/models", method="GET",
                                       headers={"Authorization": f"Bearer {klucz}", "User-Agent": "DoradcaGier/1.0"})
    try:
        with urllib.request.urlopen(zapytanie, timeout=limit_czasu):
            return True
    except urllib.error.HTTPError as e:
        if e.code in (401, 403) or (e.code == 400 and "API_KEY_INVALID" in e.read()[:500].decode("utf-8", "replace")):
            raise LLMError("klucz", "dostawca odrzucił klucz")
        if e.code == 429:
            return True  # klucz działa, tylko limit chwilowo wyczerpany
        raise LLMError("http", str(e.code))
    except Exception as e:  # brak sieci, przekroczony czas
        raise LLMError("polaczenie", f"{type(e).__name__}: {e}")


def klucz_lokalny(plik_env):
    """Klucz do uruchomienia na własnym komputerze: zmienna środowiskowa DORADCA_KLUCZ albo wiersz DORADCA_KLUCZ=…
    w pliku .env (wzór: .env.example; plik .env jest w .gitignore). Zwraca pusty napis, gdy klucza nie ma.
    Klucz trafia tylko do pamięci sesji aplikacji: nie zapisujemy go ani nie logujemy."""
    klucz = os.environ.get("DORADCA_KLUCZ", "")
    linie = []
    if not klucz.strip():
        try:
            with open(plik_env, encoding="utf-8") as f:
                linie = f.read().splitlines()
        except OSError:
            pass
    for linia in linie:
        nazwa, znak, wartosc = linia.partition("=")
        if znak and nazwa.strip().removeprefix("export ").strip() == "DORADCA_KLUCZ":
            klucz = wartosc.split(" #")[0].strip().strip("\"'")
    return "".join(klucz.split())
