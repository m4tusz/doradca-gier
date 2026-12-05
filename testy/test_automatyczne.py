"""Testy automatyczne Doradcy gier na fałszywym serwerze modelu (bez klucza, tylko biblioteka standardowa).

    python -m unittest testy/test_automatyczne.py -v
    albo: python testy/test_automatyczne.py

Uruchamiaj przed każdym commitem. Fałszywy serwer startuje w tym samym procesie na wolnym porcie.
Odpowiedzi atrapy nie są odpowiedziami modelu: testy sprawdzają kod (reguły, szablony, dobór, walidator),
a nie jakość odpowiedzi prawdziwego modelu.
"""
import copy
import re
import sys
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path

KATALOG = Path(__file__).resolve().parent
sys.path.insert(0, str(KATALOG.parent))
sys.path.insert(0, str(KATALOG))

import chatbot  # noqa: E402
import falszywy_serwer  # noqa: E402

T = chatbot.T


class ZSerwerem(unittest.TestCase):
    """Wspólny fałszywy serwer modelu i pomocnicze funkcje rozmowy."""

    @classmethod
    def setUpClass(cls):
        cls.serwer = ThreadingHTTPServer(("127.0.0.1", 0), falszywy_serwer.Obsluga)
        cls.serwer.daemon_threads = True
        threading.Thread(target=cls.serwer.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.serwer.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.serwer.shutdown()

    def setUp(self):
        falszywy_serwer.TRYB.update(tryb="ok", zapytania=0, opoznienie=0.0)
        self.stan = chatbot.nowy_stan()

    def napisz(self, wiadomosc, klucz="test"):
        ust = {"url": self.url, "klucz": klucz, "model": "openai/gpt-oss-120b", "model_nlu": "openai/gpt-oss-20b",
               "wersja": "A3"}
        return chatbot.odpowiedz(self.stan, wiadomosc, ust)


class FR(ZSerwerem):
    """FR_001–FR_009 z Pracowni intencji (CLAUDE.md, załącznik D)."""

    def test_fr001_niska_pewnosc_prosi_o_doprecyzowanie(self):
        w = self.napisz("niejasne mam godzinę, gram na PC")
        self.assertEqual(w["tekst"], T["nie_rozumiem"])
        self.assertEqual(w["propozycje"], [])
        self.assertEqual(w["przyciski"], chatbot.PRZYCISKI_PRZYKLADY)

    def test_fr002_dwie_sprawy_po_rowno_pytanie_o_ktora(self):
        self.napisz("mam godzinę, gram na PC")
        w = self.napisz("a hades?")
        self.assertEqual(w["intencja"], "dwie_sprawy")
        self.assertIn("czy o", w["tekst"])
        self.assertEqual(len(w["przyciski"]), 2)
        self.assertEqual(self.stan["niezrozumiane"], 0)  # to nie jest niezrozumienie

    def test_fr003_spoza_zakresu_wymienia_trzy_sprawy(self):
        w = self.napisz("jaka jutro będzie pogoda?")
        self.assertEqual(w["intencja"], "poza_zakresem")
        for sprawa in ("dobrać grę", "informacje o grach", "pojęcia z gier"):
            self.assertIn(sprawa, w["tekst"])
        self.assertTrue(w["przyciski"])  # US_021: przykładowe pytanie do kliknięcia

    def test_fr004_fr005_trzy_rozne_komunikaty_i_przekazanie(self):
        w1, w2, w3, w4 = (self.napisz("xyzzy") for _ in range(4))
        self.assertEqual([w1["tekst"], w2["tekst"], w3["tekst"]], [T["nie_rozumiem"], T["nie_rozumiem_2"], T["nie_rozumiem_3"]])
        self.assertEqual(w1["przyciski"], chatbot.PRZYCISKI_PRZYKLADY)  # US_019: dwa przykłady do kliknięcia
        self.assertEqual(w2["przyciski"], chatbot.PRZYCISKI_SPRAWY)
        self.assertFalse(w1.get("czlowiek") or w2.get("czlowiek"))  # przekazanie dopiero po 3 próbach
        self.assertTrue(w3["czlowiek"])
        self.assertEqual(w4["tekst"], T["nie_rozumiem_3"])

    def test_fr005_licznik_zerowany_po_zrozumianej_wiadomosci(self):
        self.napisz("xyzzy")
        self.napisz("mam godzinę, gram na PC")
        self.assertEqual(self.napisz("xyzzy")["tekst"], T["nie_rozumiem"])

    def test_fr006_przekazanie_mowi_o_emailu_w_2_dni(self):
        for klucz in ("prosba_o_czlowieka", "nie_rozumiem_3"):
            self.assertIn("e-mailem", T[klucz])
            self.assertIn("2 dni roboczych", T[klucz])

    def test_fr007_prosba_o_czlowieka_od_razu(self):
        w = self.napisz("chcę porozmawiać z człowiekiem")
        self.assertEqual(w["intencja"], "prosba_o_czlowieka")
        self.assertTrue(w["czlowiek"])  # okno czatu otwiera wtedy formularz bez dodatkowych pytań

    def test_fr008_frustracja_przyznaje_blad_poprawia_i_proponuje_kontakt(self):
        pierwsze = self.napisz("mam godzinę, gram na PC")["propozycje"]
        w = self.napisz("MÓWIŁEM JUŻ, COŚ INNEGO!!!")
        self.assertTrue(w["tekst"].startswith(T["frustracja_wstep"]))
        self.assertTrue(w["tekst"].endswith(T["frustracja_kontakt"]))
        self.assertTrue(w["czlowiek"])
        self.assertTrue(w["propozycje"])
        self.assertFalse(set(w["propozycje"]) & set(pierwsze))  # poprzednie propozycje odrzucone

    def test_fr008_bez_poprzednich_propozycji_zwykla_odpowiedz(self):
        w = self.napisz("MAM GODZINĘ, GRAM NA PC")
        self.assertFalse(w["tekst"].startswith(T["frustracja_wstep"]))

    def test_fr009_problemowe_granie_w_prosbie_najpierw_wsparcie(self):
        w = self.napisz("gram codziennie do trzeciej w nocy i zawalę sesję, poleć coś na PC")
        self.assertEqual(w["intencja"], "problem_w_prosbie")
        self.assertIn("800 70 2222", w["tekst"])
        self.assertEqual(w["propozycje"], [])
        self.assertEqual(w["przyciski"], chatbot.PRZYCISKI_PO_WSPARCIU)
        w2 = self.napisz("Poproszę jednak propozycję gry")  # wyraźna prośba → dopiero teraz dobór
        self.assertTrue(w2["propozycje"])

    def test_fr009_tak_po_wsparciu_wraca_do_doboru(self):
        self.napisz("gram codziennie do trzeciej w nocy i zawalę sesję, poleć coś na PC")
        self.assertTrue(self.napisz("tak")["propozycje"])

    def test_fr009_nie_po_wsparciu_bez_doboru(self):
        self.napisz("gram codziennie do trzeciej w nocy i zawalę sesję, poleć coś na PC")
        w = self.napisz("nie")
        self.assertEqual(w["tekst"], T["bez_doboru"])
        self.assertEqual(w["propozycje"], [])

    def test_problem_z_graniem_bez_gier(self):
        w = self.napisz("gram do rana i nie umiem odpuścić")
        self.assertEqual(w["intencja"], "problem_z_graniem")
        self.assertIn("800 70 2222", w["tekst"])
        self.assertEqual(w["propozycje"], [])
        self.assertFalse(w.get("czlowiek"))  # przycisk do zespołu nie jest wsparciem psychologicznym

    def test_zaprzeczenie_po_propozycjach_daje_nowe(self):
        pierwsze = self.napisz("mam godzinę, gram na PC")["propozycje"]
        w = self.napisz("nie")
        self.assertTrue(w["propozycje"])
        self.assertFalse(set(w["propozycje"]) & set(pierwsze))

    def test_potwierdzenie_bez_kontekstu(self):
        self.assertEqual(self.napisz("tak")["tekst"], T["potwierdzenie"])


class Szablony(unittest.TestCase):
    """Konwencje z CLAUDE.md (punkt 7): forma „my”, bez form zależnych od płci, bez emotikonów."""

    ZAKAZANE = re.compile(r"\b\w+(łeś|łaś|łbyś|łabyś)\b|\b(zmęczony|zmęczona|gotowy|gotowa)\b|"
                          r"\b(mogę|pomogę|polecę|pomagam|nie wiem|jestem)\b", re.IGNORECASE)

    def test_szablony_bez_form_meskich_i_w_formie_my(self):
        for klucz, tekst in T.items():
            self.assertIsNone(self.ZAKAZANE.search(tekst), f"{klucz}: {tekst}")

    def test_przyciski_bez_form_zaleznych_od_plci(self):
        for tekst in (chatbot.PRZYCISKI_CZAS + chatbot.PRZYCISKI_PRZYKLADY + chatbot.PRZYCISKI_SPRAWY
                      + chatbot.PRZYCISKI_PO_WSPARCIU):
            self.assertIsNone(re.search(r"\b(zmęczony|zmęczona|\w+łeś|\w+łaś)\b", tekst, re.IGNORECASE), tekst)

    def test_szablony_bez_emotikonow(self):
        for klucz, tekst in T.items():
            self.assertIsNone(re.search("[\U0001F300-\U0001FAFF☀-➿]", tekst), klucz)

    def test_powitanie_mowi_o_ai_i_ma_najwyzej_300_znakow(self):
        self.assertIn("sztucznej inteligencji", T["powitanie"])
        self.assertLessEqual(len(T["powitanie"]), 300)

    def test_wykrywanie_frustracji_i_problemu(self):
        for t in ("MÓWIŁEM JUŻ, ŻE NA SWITCHA", "mówiłam już, że PC", "to beznadzieja", "Mam godzinę!!!"):
            self.assertTrue(chatbot.sygnaly_frustracji(t), t)
        for t in ("mam godzinę, gram na PC", "dzięki"):
            self.assertFalse(chatbot.sygnaly_frustracji(t), t)
        for t in ("gram codziennie do trzeciej w nocy i zawalę sesję", "gram całe noce", "nie mogę przestać grać"):
            self.assertTrue(chatbot.sygnaly_problemu(t), t)
        self.assertFalse(chatbot.sygnaly_problemu("mam godzinę na PC"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
