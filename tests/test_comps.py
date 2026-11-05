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


if __name__ == "__main__":
    unittest.main()
