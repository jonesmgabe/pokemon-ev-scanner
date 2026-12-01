"""Reprint and vintage-edition title guards."""
import unittest
from scanner.titles import is_reprint, edition_of, title_compatible, edition_compatible

MAGIKARP_30TH = "Magikarp 203/193 2026 30th Celebration Classic - Paldea Evolved TAG 10"
CHARIZARD_30TH = "Charizard 2026 Pokémon TCG 30th Classic Base Set #4/102 Holo English TAG 10"
LUGIA_UNL = "Pokemon Lugia Neo Genesis Unlimited Holo Rare 9/111 BGS 8"
LUGIA_1ST = "Pokemon Lugia Neo Genesis 1st Edition Holo Rare 9/111 BGS 8"
KARP_ORIG = "Paldea Evolved Magikarp 203/193 Illustration Rare TAG 10"
ZARD_ORIG = "1999 Pokemon Base Set Charizard 4/102 Holo PSA 8"


class ReprintDetect(unittest.TestCase):
    def test_sample_false_steal_titles(self):
        self.assertTrue(is_reprint(MAGIKARP_30TH))
        self.assertTrue(is_reprint(CHARIZARD_30TH))
        self.assertTrue(is_reprint("2021 Pokemon Celebrations Charizard 4/102 PSA 10"))
        self.assertTrue(is_reprint("Charizard 4/102 Base Set KSA TAG 10"))
        self.assertTrue(is_reprint("Pokemon Celebrations Classic Collection Charizard 4/102 PSA 10"))
        # Abbreviated seller shorthand seen on a Venusaur BGS 9 sold comp
        self.assertTrue(is_reprint(
            "VENUSAUR HOLO POKEMON CELEB CLSC COLL. HOLOFOIL BASE SET EN 2021 15/102 BGS 9"))
        # Bare 2021 on a real 2021 set must not be treated as a Celebrations reprint
        self.assertFalse(is_reprint(
            "2021 Pokemon Japanese Houndoom FA Single Strike Master #089 PSA 10"))


    def test_genuine_originals_are_not_reprints(self):
        self.assertFalse(is_reprint(LUGIA_UNL))
        self.assertFalse(is_reprint(KARP_ORIG))
        self.assertFalse(is_reprint(ZARD_ORIG))
        self.assertFalse(is_reprint("Base Set Charizard 4/102 PSA 7"))
        self.assertFalse(is_reprint(""))


class EditionDetect(unittest.TestCase):
    def test_editions(self):
        self.assertEqual(edition_of(LUGIA_UNL), "unlimited")
        self.assertEqual(edition_of(LUGIA_1ST), "1st")
        self.assertEqual(edition_of("Base Set Shadowless Charizard 4/102 PSA 8"), "shadowless")
        self.assertEqual(edition_of("1st Edition Shadowless Venusaur 15/102 PSA 7"), "1st")
        self.assertIsNone(edition_of("Base Set Charizard 4/102 PSA 7"))

    def test_unmarked_listing_rejects_1st_and_shadowless_comps(self):
        self.assertTrue(edition_compatible(None, None))
        self.assertTrue(edition_compatible(None, "unlimited"))
        self.assertFalse(edition_compatible(None, "1st"))
        self.assertFalse(edition_compatible(None, "shadowless"))

    def test_named_edition_allows_unmarked_rejects_conflict(self):
        self.assertTrue(edition_compatible("unlimited", None))
        self.assertTrue(edition_compatible("unlimited", "unlimited"))
        self.assertFalse(edition_compatible("unlimited", "1st"))
        self.assertFalse(edition_compatible("unlimited", "shadowless"))
        self.assertFalse(edition_compatible("1st", "unlimited"))
        self.assertTrue(edition_compatible("1st", "1st"))


class TitleCompatible(unittest.TestCase):
    def test_reprint_not_compatible_with_original(self):
        self.assertFalse(title_compatible(KARP_ORIG, MAGIKARP_30TH))
        self.assertFalse(title_compatible(MAGIKARP_30TH, KARP_ORIG))
        self.assertTrue(title_compatible(KARP_ORIG, "Paldea Evolved Magikarp 203/193 TAG 10"))
        self.assertTrue(title_compatible(MAGIKARP_30TH, "2026 30th Celebration Classic Magikarp TAG 10"))

    def test_unlimited_not_priced_off_1st_edition(self):
        self.assertFalse(title_compatible(LUGIA_UNL, LUGIA_1ST))
        self.assertTrue(title_compatible(LUGIA_UNL, "Lugia Neo Genesis Unlimited BGS 8"))
        self.assertTrue(title_compatible(LUGIA_UNL, "Lugia Neo Genesis Holo Rare 9/111 BGS 8"))


if __name__ == "__main__":
    unittest.main()
