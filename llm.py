"""Połączenie z modelem językowym przez API zgodne z OpenAI (Groq, OpenRouter i inne).

Używa tylko biblioteki standardowej Pythona, więc nie trzeba niczego instalować.
Klucz API przychodzi z okna czatu przy każdym zapytaniu i nigdzie nie jest zapisywany.
"""
import json
import re
import socket
import time
import urllib.error
import urllib.request


class LLMError(Exception):
    """Błąd wywołania modelu. Pole `rodzaj` mówi, jaki komunikat pokazać użytkownikowi."""

    def __init__(self, rodzaj, szczegoly=""):
        super().__init__(f"{rodzaj}: {szczegoly}")
        self.rodzaj = rodzaj  # klucz | limit | polaczenie | pusta | http
        self.szczegoly = szczegoly


def czat(url, klucz, model, wiadomosci, temperatura=0.4, max_tokenow=700, tryb_json=False, limit_czasu=40, ponow=True):
    """Wysyła rozmowę do modelu i zwraca tekst odpowiedzi.

    Przy przekroczeniu limitu zapytań czeka tyle, ile poda dostawca (najwyżej 25 s), i ponawia raz.
    """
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
    else:
        tresc["max_tokens"] = max_tokenow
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
        if e.code in (401, 403):
            raise LLMError("klucz", opis)
        if e.code == 429:
            m = re.search(r"try again in (?:(\d+)m)?([\d.]+)s", opis)
            czekaj = (int(m.group(1) or 0) * 60 + float(m.group(2))) if m else float(e.headers.get("retry-after") or 99)
            if ponow and czekaj <= 25:
                time.sleep(czekaj + 0.5)
                return czat(url, klucz, model, wiadomosci, temperatura, max_tokenow, tryb_json, limit_czasu, ponow=False)
            raise LLMError("limit", opis)
        if e.code == 400 and tryb_json and "response_format" in opis:
            # niektóre modele nie obsługują trybu JSON: próbujemy bez niego
            return czat(url, klucz, model, wiadomosci, temperatura, max_tokenow, False, limit_czasu, ponow)
        raise LLMError("http", f"{e.code} {opis}")
    except (urllib.error.URLError, socket.timeout, ConnectionError) as e:
        raise LLMError("polaczenie", str(e))
    except Exception as e:  # każdy inny błąd połączenia: komunikat zamiast awarii programu
        raise LLMError("polaczenie", f"{type(e).__name__}: {e}")
    try:
        tekst = dane["choices"][0]["message"].get("content") or ""
    except (KeyError, IndexError, TypeError):
        raise LLMError("pusta", str(dane)[:200])
    if not tekst.strip():
        raise LLMError("pusta", "model zwrócił pustą odpowiedź")
    return tekst.strip()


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
        if e.code in (401, 403):
            raise LLMError("klucz", "dostawca odrzucił klucz")
        if e.code == 429:
            return True  # klucz działa, tylko limit chwilowo wyczerpany
        raise LLMError("http", str(e.code))
    except Exception as e:  # brak sieci, przekroczony czas
        raise LLMError("polaczenie", f"{type(e).__name__}: {e}")
