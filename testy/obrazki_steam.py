"""Jednorazowe wyszukanie okładek gier z katalogu w sklepie Steam.

    python testy/obrazki_steam.py

Dla każdej gry pyta publiczne wyszukiwanie sklepu Steam (bez klucza) i przyjmuje wynik tylko wtedy,
gdy nazwa zgadza się dokładnie (po ujednoliceniu wielkości liter i znaków). Potem sprawdza, czy obrazek
header.jpg się ładuje. Wynik zapisuje w dane/obrazki.json. Gry bez wyniku (np. tylko na Nintendo Switch)
dostają w aplikacji okładkę zastępczą. Okładki są materiałami promocyjnymi wydawców, wyświetlanymi
z serwerów Steam (nie kopiujemy ich do repozytorium).
"""
import json
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

KATALOG = Path(__file__).resolve().parent.parent
# tytuły, pod którymi gra jest w sklepie Steam, jeśli różnią się od katalogu
NAZWY_STEAM = {
    "God of War (2018)": "God of War",
    "Civilization VI": "Sid Meier's Civilization VI",
    "Tetris Effect: Connected": "Tetris Effect: Connected",
    "Life is Strange": "Life is Strange - Episode 1",
    "Grand Theft Auto V": "Grand Theft Auto V Enhanced",
}
# gry, które w sklepie mają dopisek w nazwie (np. „Final Cut”); identyfikator jest przyjmowany tylko wtedy,
# gdy nazwa ze sklepu (appdetails) zawiera tytuł z katalogu
ZNANE_ID = {"Spiritfarer": 972660, "The Witcher 3: Wild Hunt": 292030, "Life is Strange": 319630,
            "Rocket League": 252950, "Disco Elysium": 632470, "Ghost of Tsushima": 2215430, "Subnautica": 264710}
OBRAZEK = "https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/{id}/header.jpg"


def norm(s):
    s = unicodedata.normalize("NFKD", re.sub("[™®]", "", s.lower()))
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def pobierz(url):
    zap = urllib.request.Request(url, headers={"User-Agent": "DoradcaGier/1.0 (projekt studencki)"})
    with urllib.request.urlopen(zap, timeout=20) as odp:
        return odp.status, odp.read()


def main():
    gry = json.loads((KATALOG / "dane" / "katalog_gier.json").read_text(encoding="utf-8"))["gry"]
    wynik, brak = {}, []
    for g in gry:
        szukana = NAZWY_STEAM.get(g["tytul"], g["tytul"])
        url = "https://store.steampowered.com/api/storesearch/?" + urllib.parse.urlencode(
            {"term": szukana, "cc": "pl", "l": "english"})
        elementy = []
        for proba in range(3):
            try:
                _, dane = pobierz(url)
                elementy = json.loads(dane).get("items", [])
                break
            except Exception as e:  # sieć albo limit: ponawiamy, potem gra zostaje bez okładki
                print(f"{g['id']} {g['tytul']}: błąd wyszukiwania {e}", file=sys.stderr)
                time.sleep(2)
        trafienie = next((e for e in elementy if e.get("type") == "app" and norm(e["name"]) == norm(szukana)), None)
        if not trafienie and g["tytul"] in ZNANE_ID:
            app = ZNANE_ID[g["tytul"]]
            for proba in range(3):
                try:
                    _, dane = pobierz(f"https://store.steampowered.com/api/appdetails?appids={app}&filters=basic")
                    d = json.loads(dane)[str(app)]
                    if d.get("success") and norm(g["tytul"]) in norm(d["data"]["name"]):
                        trafienie = {"id": app, "name": d["data"]["name"]}
                    break
                except Exception:
                    time.sleep(2)
        if trafienie:
            obraz = OBRAZEK.format(id=trafienie["id"])
            status = 0
            for proba in range(3):
                try:
                    status, _ = pobierz(obraz)
                    break
                except Exception:
                    time.sleep(2)
            if status != 200:  # nowsze gry mają w adresie okładki dodatkowy identyfikator: podaje go appdetails
                try:
                    _, dane = pobierz(f"https://store.steampowered.com/api/appdetails?appids={trafienie['id']}&filters=basic")
                    obraz = json.loads(dane)[str(trafienie["id"])]["data"]["header_image"].split("?")[0]
                    status, _ = pobierz(obraz)
                except Exception as e:
                    print(f"{g['id']} {g['tytul']}: brak okładki {e}", file=sys.stderr)
            if status == 200:
                wynik[g["id"]] = {"steam_appid": trafienie["id"], "nazwa_steam": trafienie["name"], "obrazek": obraz}
                print(f"{g['id']} {g['tytul']}: {trafienie['id']} ({trafienie['name']})")
            else:
                brak.append(g["tytul"])
        else:
            brak.append(g["tytul"])
            print(f"{g['id']} {g['tytul']}: brak dokładnego trafienia "
                  f"({', '.join(e['name'] for e in elementy[:3]) or 'nic'})")
        time.sleep(0.4)  # grzecznie wobec sklepu Steam
    (KATALOG / "dane" / "obrazki.json").write_text(json.dumps(
        {"opis": "Okładki gier ze sklepu Steam (header.jpg). Gry bez wpisu mają okładkę zastępczą w aplikacji.",
         "zrodlo": "store.steampowered.com, wyszukiwanie z dokładną zgodnością nazwy",
         "gry": wynik}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nZnaleziono {len(wynik)} z {len(gry)}. Bez okładki: {', '.join(brak)}")


if __name__ == "__main__":
    main()
