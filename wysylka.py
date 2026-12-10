"""Wysyłka zgłoszenia do zespołu e-mailem (US_016), tylko biblioteka standardowa.

Dane skrzynki, z której aplikacja wysyła zgłoszenia, są w sekretach Streamlit (.streamlit/secrets.toml lokalnie,
„Settings → Secrets” na Streamlit Community Cloud), nigdy w repozytorium:

    [smtp]
    serwer = "smtp.gmail.com"
    port = 465
    uzytkownik = "adres skrzynki do wysyłki"
    haslo = "hasło aplikacji tej skrzynki"

Bez tych danych aplikacja nie wysyła sama, tylko otwiera program pocztowy użytkownika z gotową wiadomością.
"""
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr

POLA = ("serwer", "port", "uzytkownik", "haslo")


class BladWysylki(Exception):
    """Nie udało się wysłać zgłoszenia (US_016, negatywny): pokazujemy adres zespołu zamiast potwierdzenia."""


def skonfigurowana(smtp):
    return bool(smtp) and all(str(smtp.get(p) or "").strip() for p in POLA)


def wyslij(smtp, do, temat, tresc, odpowiedz_do="", limit_czasu=20):
    """Wysyła zwykły e-mail tekstowy. Adres do odpowiedzi trafia do nagłówka Reply-To, a nie do logów."""
    if not skonfigurowana(smtp):
        raise BladWysylki("brak konfiguracji skrzynki")
    wiad = EmailMessage()
    wiad["Subject"] = temat
    wiad["From"] = formataddr(("Doradca gier", smtp["uzytkownik"]))
    wiad["To"] = do
    if odpowiedz_do:
        wiad["Reply-To"] = odpowiedz_do
    wiad.set_content(tresc)
    port = int(smtp["port"])
    try:
        if port == 465:
            polaczenie = smtplib.SMTP_SSL(smtp["serwer"], port, timeout=limit_czasu,
                                          context=ssl.create_default_context())
        else:
            polaczenie = smtplib.SMTP(smtp["serwer"], port, timeout=limit_czasu)
        with polaczenie as s:
            if port != 465 and smtp.get("starttls", True):  # starttls = false tylko do testu z lokalnym serwerem
                s.starttls(context=ssl.create_default_context())
            s.login(smtp["uzytkownik"], smtp["haslo"])
            s.send_message(wiad)
    except (smtplib.SMTPException, OSError) as e:
        raise BladWysylki(type(e).__name__) from None  # bez szczegółów: mogą zawierać dane logowania
