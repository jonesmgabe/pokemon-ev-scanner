"""Tests for own_comps / peer_comps snapshots from PriceCharting sold data."""
import unittest
from scanner.pricecharting import comp_snapshot, fair_value

PROD = {
    "guide": {"Grade 8": 200.0, "PSA 10": 1000.0, "CGC 10": 900.0, "BGS 10": 950.0},
    "pop": {},
    "comps": {
        "Grade 8": [
            {"date": "2026-11-01", "title": "Charizard PSA 8 Base", "price": 180, "link": "https://ebay.com/itm/1"},
            {"date": "2026-10-28", "title": "Charizard PSA 8 NM", "price": 190, "link": "https://ebay.com/itm/2"},
            {"date": "2026-10-20", "title": "Charizard PSA 8", "price": 170, "link": None},
            {"date": "2026-10-18", "title": "Charizard PSA 8", "price": 175},
            {"date": "2026-10-15", "title": "Charizard PSA 8", "price": 185},
            {"date": "2026-10-10", "title": "Charizard PSA 8", "price": 200},
            {"date": "2026-11-02", "title": "Charizard CGC 8", "price": 140, "link": "https://ebay.com/itm/3"},
            {"date": "2026-10-25", "title": "Charizard CGC 8", "price": 150},
            {"date": "2026-10-12", "title": "Charizard CGC 8", "price": 145},
            {"date": "2026-10-05", "title": "Charizard BGS 8", "price": 160},
            {"date": "2026-09-01", "title": "Charizard BGS 8", "price": 155},
            {"date": "2026-11-03", "title": "Charizard TAG 8", "price": 120},
        ],
        "PSA 10": [
            {"date": "2026-11-04", "title": "Charizard PSA 10", "price": 1100, "link": "https://ebay.com/itm/10"},
            {"date": "2026-10-30", "title": "Charizard PSA 10 Gem", "price": 1050},
            {"date": "2026-10-01", "title": "Charizard PSA 10", "price": 1000},
        ],
        "CGC 10": [
            {"date": "2026-11-01", "title": "Charizard CGC 10", "price": 880},
            {"date": "2026-10-20", "title": "Charizard CGC 10", "price": 900},
        ],
        "BGS 10": [
            {"date": "2026-10-15", "title": "Charizard BGS 10", "price": 940},
        ],
    },
}


class CompSnapshot(unittest.TestCase):
    def test_own_comps_same_grader_capped(self):
        snap = comp_snapshot(PROD, 8.0, "PSA", own_n=5, peer_n=3)
        own = snap["own_comps"]
        self.assertEqual(len(own), 5)
        self.assertTrue(all("PSA 8" in c["title"] for c in own))
        self.assertEqual(own[0]["date"], "2026-11-01")
        self.assertEqual(own[0]["link"], "https://ebay.com/itm/1")
        # should not include 6th PSA sale
        self.assertNotIn("2026-10-10", [c["date"] for c in own])

    def test_peer_comps_other_graders_with_median(self):
        snap = comp_snapshot(PROD, 8.0, "PSA", own_n=5, peer_n=3)
        peers = {p["grader"]: p for p in snap["peer_comps"]}
        self.assertNotIn("PSA", peers)
        self.assertIn("CGC", peers)
        self.assertIn("BGS", peers)
        self.assertIn("TAG", peers)
        self.assertEqual(len(peers["CGC"]["sales"]), 3)
        self.assertEqual(peers["CGC"]["sales"][0]["date"], "2026-11-02")
        self.assertEqual(peers["CGC"]["median"], 145.0)  # median of 140,150,145
        self.assertEqual(peers["TAG"]["median"], 120.0)
        self.assertEqual(len(peers["BGS"]["sales"]), 2)

    def test_grade_10_own_and_peers(self):
        snap = comp_snapshot(PROD, 10.0, "PSA", own_n=5, peer_n=3)
        self.assertEqual(len(snap["own_comps"]), 3)
        self.assertEqual(snap["own_comps"][0]["price"], 1100)
        peers = {p["grader"]: p for p in snap["peer_comps"]}
        self.assertIn("CGC", peers)
        self.assertIn("BGS", peers)
        self.assertNotIn("PSA", peers)
        self.assertEqual(peers["CGC"]["median"], 890.0)

    def test_no_data_empty(self):
        snap = comp_snapshot({"comps": {}, "guide": {}, "pop": {}}, 7.0, "SGC")
        self.assertEqual(snap["own_comps"], [])
        self.assertEqual(snap["peer_comps"], [])

    def test_fair_value_still_works_with_link_field(self):
        cfg = {"comp_max_age_days": 100000, "comp_sample": 8, "min_comps": 2,
               "grader_guide_haircut": {"PSA": 1.0, "OTHER": 0.6}}
        self.assertEqual(fair_value(PROD, 8.0, "PSA", cfg)[0], 182.5)  # median of 6 PSA 8s



LUGIA_PROD = {
    "guide": {"Grade 8": 1303.0},
    "pop": {},
    "comps": {
        "Grade 8": [
            {"date": "2026-11-12", "title": "Lugia Neo Genesis Unlimited Holo 9/111 BGS 8", "price": 651},
            {"date": "2026-11-20", "title": "Lugia Neo Genesis Unlimited Holo 9/111 BGS 8", "price": 735},
            {"date": "2026-10-20", "title": "Lugia Neo Genesis 1st Edition 9/111 BGS 8", "price": 2100},
            {"date": "2026-10-15", "title": "Lugia Neo Genesis 1st Edition Holo BGS 8", "price": 2550},
            {"date": "2026-11-01", "title": "Lugia Neo Genesis Holo Rare 9/111 BGS 8", "price": 700},
        ],
    },
}

KARP_PROD = {
    "guide": {"TAG 10": 3625.0},
    "pop": {},
    "comps": {
        "TAG 10": [
            {"date": "2026-11-10", "title": "Paldea Evolved Magikarp 203/193 TAG 10", "price": 2285},
            {"date": "2026-10-20", "title": "Paldea Evolved Magikarp 203/193 IR TAG 10", "price": 3750},
            {"date": "2026-11-22", "title": "2026 30th Celebration Classic Magikarp 203/193 TAG 10", "price": 190},
        ],
    },
}

FV_CFG = {"comp_max_age_days": 100000, "comp_sample": 8, "min_comps": 2,
          "grader_guide_haircut": {"BGS": 0.85, "TAG": 1.0, "PSA": 1.0, "OTHER": 0.6}}

LISTING_LUGIA_UNL = "Pokemon Lugia Neo Genesis Unlimited Holo Rare 9/111 BGS 8"
LISTING_KARP_30TH = "Magikarp 203/193 2026 30th Celebration Classic - Paldea Evolved TAG 10"
LISTING_KARP_ORIG = "Paldea Evolved Magikarp 203/193 Illustration Rare TAG 10"


class EditionAndReprintComps(unittest.TestCase):
    def test_unlimited_lugia_not_priced_off_1st_edition(self):
        fv, basis, n = fair_value(LUGIA_PROD, 8.0, "BGS", FV_CFG, listing_title=LISTING_LUGIA_UNL)
        # Unlimited 651, 735 plus unmarked 700 -> median 700, not the 1st Ed 2100s
        self.assertEqual(n, 3)
        self.assertEqual(fv, 700)
        self.assertTrue(basis.startswith("high:"))
        snap = comp_snapshot(LUGIA_PROD, 8.0, "BGS", listing_title=LISTING_LUGIA_UNL)
        titles = [c["title"] for c in snap["own_comps"]]
        self.assertEqual(len(titles), 3)
        self.assertTrue(all("1st" not in t and "Edition" not in t for t in titles))

    def test_original_magikarp_excludes_30th_reprint_comps(self):
        fv, basis, n = fair_value(KARP_PROD, 10.0, "TAG", FV_CFG, listing_title=LISTING_KARP_ORIG)
        self.assertEqual(n, 2)
        self.assertEqual(fv, 3017.5)  # median of 2285 and 3750, not 190
        snap = comp_snapshot(KARP_PROD, 10.0, "TAG", listing_title=LISTING_KARP_ORIG)
        self.assertEqual(len(snap["own_comps"]), 2)
        self.assertTrue(all("30th" not in c["title"] for c in snap["own_comps"]))

    def test_shadowless_comp_does_not_inflate_unlimited_or_unmarked(self):
        prod = {
            "guide": {"Grade 7": 100.0},
            "pop": {},
            "comps": {"Grade 7": [
                {"date": "2026-11-01", "title": "Venusaur Base Set Unlimited PSA 7", "price": 80},
                {"date": "2026-11-02", "title": "Venusaur Base Set Unlimited PSA 7", "price": 90},
                {"date": "2026-11-03", "title": "Venusaur Base Set Shadowless PSA 7", "price": 400},
            ]},
        }
        listing = "Venusaur Base Set Unlimited 15/102 PSA 7"
        fv, _, n = fair_value(prod, 7.0, "PSA", FV_CFG, listing_title=listing)
        self.assertEqual(n, 2)
        self.assertEqual(fv, 85)
        # Unmarked listing also must not use the Shadowless sale
        fv2, _, n2 = fair_value(prod, 7.0, "PSA", FV_CFG, listing_title="Venusaur Base Set 15/102 PSA 7")
        self.assertEqual(n2, 2)
        self.assertEqual(fv2, 85)


if __name__ == "__main__":
    unittest.main()
