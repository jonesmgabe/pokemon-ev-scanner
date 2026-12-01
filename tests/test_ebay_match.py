"""Unit tests for strict eBay watchlist title matching."""
import unittest
from scanner.ebay import listing_matches, parse_grade, search_query

BASE_ZARD = {
    "name": "Charizard",
    "set": "Base Set",
    "set_aliases": ["Base Set", "BaseSet"],
    "number": "4/102",
    "language": "English",
    "product_url": "https://www.pricecharting.com/game/pokemon-base-set/charizard-4",
}

BASE_BLAST = {
    "name": "Blastoise",
    "set": "Base Set",
    "set_aliases": ["Base Set", "BaseSet"],
    "number": "2/102",
    "language": "English",
    "product_url": "https://www.pricecharting.com/game/pokemon-base-set/blastoise-2",
}

BASE_VENU = {
    "name": "Venusaur",
    "set": "Base Set",
    "set_aliases": ["Base Set", "BaseSet"],
    "number": "15/102",
    "language": "English",
    "product_url": "https://www.pricecharting.com/game/pokemon-base-set/venusaur-15",
}


class MatchAccept(unittest.TestCase):
    def test_genuine_base_charizard(self):
        title = "Base Set Charizard 4/102 PSA 7"
        self.assertTrue(listing_matches(title, BASE_ZARD))
        self.assertEqual(parse_grade(title), ("PSA", 7.0))

    def test_genuine_with_year(self):
        title = "1999 Pokemon Base Set Charizard 4/102 Holo PSA 8"
        self.assertTrue(listing_matches(title, BASE_ZARD))


class MatchReject(unittest.TestCase):
    def test_celebrations_classic_collection(self):
        self.assertFalse(listing_matches(
            "Pokemon Celebrations Classic Collection Charizard 4/102 PSA 10", BASE_ZARD))

    def test_evolutions_charizard(self):
        self.assertFalse(listing_matches(
            "Pokemon Evolutions Charizard 11/108 PSA 9", BASE_ZARD))

    def test_blastoise_ex_wrong_set(self):
        self.assertFalse(listing_matches(
            "Blastoise ex 202/165 Scarlet Violet 151 PSA 10", BASE_BLAST))

    def test_japanese_card(self):
        self.assertFalse(listing_matches(
            "Japanese Base Set Charizard 4/102 PSA 7", BASE_ZARD))
        self.assertFalse(listing_matches(
            "JP Base Set Blastoise 2/102 PSA 8", BASE_BLAST))

    def test_blastoise_piplup_gx(self):
        self.assertFalse(listing_matches(
            "Blastoise & Piplup GX Tag Team PSA 10", BASE_BLAST))

    def test_dark_blastoise(self):
        self.assertFalse(listing_matches(
            "Dark Blastoise 3/82 Team Rocket PSA 9", BASE_BLAST))

    def test_wrong_number_same_name(self):
        self.assertFalse(listing_matches(
            "Base Set Charizard 4/102 PSA 7", BASE_VENU))

    def test_missing_set_name(self):
        # number alone is not enough — Celebrations also uses 4/102
        self.assertFalse(listing_matches("Charizard 4/102 PSA 7", BASE_ZARD))

    def test_no_grade(self):
        title = "Base Set Charizard 4/102 Holo NM"
        self.assertTrue(listing_matches(title, BASE_ZARD))  # set+number ok
        self.assertEqual(parse_grade(title), (None, None))  # but grade required by caller


class SearchQuery(unittest.TestCase):
    def test_query_includes_number_and_set(self):
        q = search_query(BASE_ZARD)
        self.assertIn("4/102", q)
        self.assertIn("Base Set", q)
        self.assertIn("Charizard", q)


class AllowKeywords(unittest.TestCase):
    def test_umbreon_ex_prismatic_allowed(self):
        entry = {
            "name": "Umbreon ex",
            "set": "Prismatic Evolutions",
            "set_aliases": ["Prismatic Evolutions", "Prismatic"],
            "number": "161/131",
            "language": "English",
            "allow_keywords": ["ex", "Evolutions"],
        }
        self.assertTrue(listing_matches(
            "Umbreon ex 161/131 Prismatic Evolutions PSA 10", entry))

    def test_dark_charizard_allowed(self):
        entry = {
            "name": "Dark Charizard",
            "set": "Team Rocket",
            "set_aliases": ["Team Rocket"],
            "number": "21/82",
            "language": "English",
            "allow_keywords": ["Dark"],
        }
        self.assertTrue(listing_matches(
            "Dark Charizard 21/82 Team Rocket PSA 8", entry))



PALDEA_KARP = {
    "name": "Magikarp",
    "set": "Paldea Evolved",
    "set_aliases": ["Paldea Evolved"],
    "number": "203/193",
    "language": "English",
    "product_url": "https://www.pricecharting.com/game/pokemon-paldea-evolved/magikarp-203",
}

NEO_LUGIA = {
    "name": "Lugia",
    "set": "Neo Genesis",
    "set_aliases": ["Neo Genesis"],
    "number": "9/111",
    "language": "English",
    "product_url": "https://www.pricecharting.com/game/pokemon-neo-genesis/lugia-9",
}


class ReprintAndEditionTitles(unittest.TestCase):
    def test_30th_classic_magikarp_rejected(self):
        title = "Magikarp 203/193 2026 30th Celebration Classic - Paldea Evolved TAG 10"
        self.assertFalse(listing_matches(title, PALDEA_KARP))

    def test_30th_classic_charizard_rejected(self):
        title = "Charizard 2026 Pokémon TCG 30th Classic Base Set #4/102 Holo English TAG 10"
        self.assertFalse(listing_matches(title, BASE_ZARD))

    def test_celebrations_2021_charizard_rejected(self):
        self.assertFalse(listing_matches(
            "2021 Pokemon Celebrations Charizard 4/102 PSA 10", BASE_ZARD))

    def test_ksa_reprint_rejected(self):
        self.assertFalse(listing_matches(
            "Charizard 4/102 Base Set KSA TAG 10", BASE_ZARD))

    def test_genuine_paldea_magikarp_accepted(self):
        title = "Paldea Evolved Magikarp 203/193 IR PSA 9"
        self.assertTrue(listing_matches(title, PALDEA_KARP))

    def test_genuine_unlimited_lugia_accepted(self):
        title = "Pokemon Lugia Neo Genesis Unlimited Holo Rare 9/111 BGS 8"
        self.assertTrue(listing_matches(title, NEO_LUGIA))
        self.assertEqual(parse_grade(title), ("BGS", 8.0))

    def test_1st_edition_lugia_still_rejected_for_unlimited_target(self):
        # Watchlist product is the generic/unlimited PC page; 1st Ed is a different card.
        self.assertFalse(listing_matches(
            "Pokemon Lugia Neo Genesis 1st Edition Holo Rare 9/111 BGS 8", NEO_LUGIA))


if __name__ == "__main__":
    unittest.main()
