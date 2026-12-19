"""Offline tests for the web API (fixture rows instead of the live Greenbook)."""
import json
import unittest
from unittest import mock

import web_api

ROWS = json.load(open("fixture_greenbook.json"))["data"]


def fake_search(term, *a, **k):
    by_number = [r for r in ROWS if r["NAFDAC"].replace(" ", "").upper() == term]
    return by_number or [r for r in ROWS if term.lower().split()[0] in r["product_name"].lower()]


class WebApiTest(unittest.TestCase):
    def setUp(self):
        p = mock.patch.object(web_api, "search", fake_search)
        p.start()
        self.addCleanup(p.stop)

    def test_match(self):
        r = web_api.check_json("B4-4561 Flu-Cof Tablets by Vixa Pharmaceutical")
        self.assertEqual(r["verdict"], "MATCH")
        self.assertEqual(r["record"]["product"], "Flu-Cof Tablets")
        self.assertIn("company", r["checked"])

    def test_clone(self):
        r = web_api.check_json("B4-4561 Ibucap Cold & Flu Syrup")
        self.assertEqual(r["verdict"], "MISMATCH")
        self.assertTrue(r["problems"])

    def test_clone_lists_the_genuine_number(self):
        r = web_api.check_json("B4-4561 Ibucap Cold & Flu Syrup")
        self.assertEqual([g["nafdac_number"] for g in r["genuine"]], ["B4-6718"])
        self.assertIn("B4-6718", r["message"])

    def test_number_only(self):
        self.assertEqual(web_api.check_json("B4-6718")["verdict"], "NUMBER_ONLY")

    def test_not_found(self):
        self.assertEqual(web_api.check_json("A9-0000 Panadol")["verdict"], "NOT_FOUND")

    def test_need_details(self):
        self.assertEqual(web_api.check_json("is this fake?")["verdict"], "NEED_DETAILS")

    def test_non_drug_guard(self):
        r = web_api.check_json("A1-1234 Glow skin lightening cream")
        self.assertEqual(r["verdict"], "NON_DRUG")
        self.assertIn("cosmetics and food are next", r["message"])
        self.assertEqual(web_api.check_json("is this noodles real?")["verdict"], "NON_DRUG")

    def test_found_medicine_ignores_guard_words(self):
        self.assertEqual(web_api.check_json("B4-4561 Flu-Cof Tablets by Vixa Pharmaceutical food")["verdict"], "MATCH")


if __name__ == "__main__":
    unittest.main(verbosity=2)
