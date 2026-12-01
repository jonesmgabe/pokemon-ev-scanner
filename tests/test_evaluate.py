"""evaluate() should not flag reprint listings as steals against original comps."""
import unittest
from run import evaluate

CFG = {
    "min_grade": 1, "max_grade": 10, "max_pop": 100000,
    "min_discount_pct": 25, "min_fair_value": 20,
    "comp_max_age_days": 100000, "comp_sample": 8, "min_comps": 2,
    "grader_guide_haircut": {"TAG": 1.0, "BGS": 0.85, "PSA": 1.0, "OTHER": 0.6},
}

BASE_ZARD = {
    "guide": {"TAG 10": 2500.0, "PSA 10": 32000.0},
    "pop": {},
    "comps": {
        "TAG 10": [
            {"date": "2026-01-01", "title": "Base Set Charizard 4/102 TAG 10", "price": 2500},
            {"date": "2026-01-02", "title": "Base Set Charizard 4/102 TAG 10", "price": 2500},
        ],
    },
}

KARP = {
    "guide": {"TAG 10": 3625.0},
    "pop": {},
    "comps": {
        "TAG 10": [
            {"date": "2026-11-10", "title": "Paldea Evolved Magikarp 203/193 TAG 10", "price": 2285},
            {"date": "2026-10-20", "title": "Paldea Evolved Magikarp 203/193 IR TAG 10", "price": 3750},
        ],
    },
}


class EvaluateReprintSkip(unittest.TestCase):
    def test_30th_charizard_not_a_steal(self):
        title = "Charizard 2026 Pokémon TCG 30th Classic Base Set #4/102 Holo English TAG 10"
        item = evaluate("eBay", "Charizard #4/102", "Base Set", "TAG", 10.0, 450,
                        "https://www.ebay.com/itm/377691370888", BASE_ZARD, CFG,
                        {"listing_title": title})
        self.assertIsNone(item)

    def test_30th_magikarp_not_a_steal(self):
        title = "Magikarp 203/193 2026 30th Celebration Classic - Paldea Evolved TAG 10"
        item = evaluate("eBay", "Magikarp #203/193", "Paldea Evolved", "TAG", 10.0, 190,
                        "https://www.ebay.com/itm/example", KARP, CFG,
                        {"listing_title": title})
        self.assertIsNone(item)

    def test_genuine_original_still_flags_when_actually_cheap(self):
        item = evaluate("eBay", "Magikarp #203/193", "Paldea Evolved", "TAG", 10.0, 1500,
                        "https://www.ebay.com/itm/genuine", KARP, CFG,
                        {"listing_title": "Paldea Evolved Magikarp 203/193 Illustration Rare TAG 10"})
        self.assertIsNotNone(item)
        self.assertGreaterEqual(item["discount_pct"], 25)
        self.assertEqual(item["comps_used"], 2)


if __name__ == "__main__":
    unittest.main()
