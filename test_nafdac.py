"""Offline tests: real Greenbook rows saved in fixture_greenbook.json, no network."""
import json
import unittest

from nafdac_task import answer, parse

ROWS = json.load(open("fixture_greenbook.json"))["data"]


class NafdacTaskTest(unittest.TestCase):
    def test_parse_free_text(self):
        p = parse("Is this real? NAFDAC no B4 - 4561, Flu-Cof Tablets by Vixa Pharmaceutical")
        self.assertEqual(p["nafdac_number"], "B4-4561")
        self.assertEqual(p["form"], "tablet")
        self.assertIn("Flu-Cof", p["name"])
        self.assertIn("Vixa", p["manufacturer"])

    def test_genuine_pack(self):
        title, body, _ = answer("B4-4561 Flu-Cof tablet", ROWS)
        self.assertEqual(title, "Matches NAFDAC's record")
        self.assertIn("embossed with", body)

    def test_copied_number_caught(self):
        title, body, actions = answer("B4-4561 Ibucap Cold & Flu Syrup", ROWS)
        self.assertEqual(title, "Warning: details don't match")
        self.assertIn("0800-162-3322", " ".join(actions))

    def test_unknown_number(self):
        self.assertEqual(answer("A9-0000 Panadol", ROWS)[0], "Not found")

    def test_number_only_shows_record(self):
        title, body, _ = answer("B4-6718", ROWS)
        self.assertEqual(title, "Compare your pack")
        self.assertIn("Ibucap", body)

    def test_no_number_asks_for_details(self):
        self.assertEqual(answer("is my drug fake?", ROWS)[0], "Send me the pack details")


if __name__ == "__main__":
    unittest.main(verbosity=2)
