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
        title, body, _ = answer("A9-0000 Panadol", ROWS)
        self.assertEqual(title, "Not in NAFDAC's online Greenbook")
        self.assertIn("doesn't prove", body)
        self.assertNotIn("do not use the product", body)

    def test_number_only_shows_record(self):
        title, body, _ = answer("B4-6718", ROWS)
        self.assertEqual(title, "Compare your pack")
        self.assertIn("Ibucap", body)

    def test_no_number_asks_for_details(self):
        self.assertEqual(answer("is my drug fake?", ROWS)[0], "Send me the pack details")

    # v2: fixes found by testing v1 in ASI:One
    def test_talk_to_mention_with_number_only(self):
        # v1 read "Talk to" as the product name and gave a false warning.
        title, body, _ = answer("Talk to @authentick B4-6718", ROWS)
        self.assertEqual(title, "Compare your pack")
        self.assertIn("Ibucap", body)

    def test_talk_to_mention_with_details(self):
        title, body, _ = answer("Talk to @authentick B4-4561 Flu-Cof Tablets by Vixa Pharmaceutical", ROWS)
        self.assertEqual(title, "Matches NAFDAC's record")
        title, _, _ = answer("@agent1qtaktgfwfqf6mjn7y3wn2z0jnpfsswpmvq8c5mt7x3qdf3tfr9rlu97wlms B4-4561 Ibucap Cold & Flu Syrup", ROWS)
        self.assertEqual(title, "Warning: details don't match")

    def test_text_is_clean(self):
        _, body, _ = answer("B4-4561 Flu-Cof Tablets by Vixa Pharmaceutical", ROWS)
        self.assertIn("1 x 4's", body)
        self.assertNotIn("&", body.replace("&amp", ""))
        self.assertIn("looks like: Orange colored", body)
        self.assertIn('"FLU-COF"', body)

    def test_ingredients_paired_with_strengths(self):
        _, body, _ = answer("B4-4561 Flu-Cof Tablets", ROWS)
        self.assertIn("Paracetamol 325 mg", body)
        self.assertIn("Dextromethorphan 15 mg", body)

    def test_reply_says_what_was_checked(self):
        _, body, _ = answer("B4-4561 Flu-Cof Tablets by Vixa Pharmaceutical", ROWS)
        self.assertIn("Name, company and form on your pack match", body)
        self.assertIn("did not check the strength", body)
        self.assertNotIn("Every detail", body)

    # v2: changes from @gaurav's review
    def test_asks_for_missing_strength(self):
        _, body, _ = answer("B4-4561 Flu-Cof Tablets by Vixa Pharmaceutical", ROWS)
        self.assertIn("What strength is printed on your pack?", body)
        self.assertIn("325 mg", body)
        _, body, _ = answer("B4-4561 Flu-Cof Tablets 325 mg by Vixa", ROWS)
        self.assertNotIn("What strength is printed", body)

    def test_status_shown_before_details(self):
        _, body, _ = answer("B4-4561 Flu-Cof Tablets by Vixa Pharmaceutical", ROWS)
        self.assertIn("Ongoing Renewal", body)
        self.assertLess(body.index("Ongoing Renewal"), body.index("**NAFDAC's record for"))

    def test_safety_checklist(self):
        _, body, _ = answer("B4-4561 Flu-Cof Tablets by Vixa Pharmaceutical", ROWS)
        self.assertIn("- [ ] Seal unbroken", body)
        self.assertIn("- [ ] Expiry date", body)

    # v4: found with a real Avrocid pack ("Manufactured by SKG-Pharma Ltd. For: Avro Pharma Ltd.")
    def test_company_only_difference_is_a_caution_not_a_warning(self):
        title, body, _ = answer("B4-4561 Flu-Cof Tablets by SKG-Pharma Ltd", ROWS)
        self.assertEqual(title, "Matches NAFDAC's record")
        self.assertIn("registered holder", body)

    def test_wrong_name_still_warns_even_with_right_company(self):
        title, _, _ = answer("B4-4561 Ibucap Cold & Flu Syrup by Vixa Pharmaceutical", ROWS)
        self.assertEqual(title, "Warning: details don't match")

    # v4: review by @swiftbotlabs, people type "B4 4561" or "B44561"
    def test_number_with_space_or_no_dash(self):
        for text in ["Flu-Cof tablets, NAFDAC no. B4 4561, made by Vixa", "B44561 Flu-Cof Tablets"]:
            title, _, _ = answer(text, ROWS)
            self.assertEqual(title, "Matches NAFDAC's record", text)

    def test_doses_are_not_numbers(self):
        self.assertIsNone(parse("Panadol 500mg 10 tablets"))

    def test_register_text_has_no_stray_underscores(self):
        from greenbook import _clean
        self.assertEqual(_clean("Avrocid Suspension_"), "Avrocid Suspension")

    # v4: idea borrowed from a ChatGPT test, which found Ibucap's real number
    def test_mismatch_shows_the_genuine_number(self):
        _, body, _ = answer("B4-4561 Ibucap Cold & Flu Syrup", ROWS, name_rows=ROWS)
        self.assertIn("What the genuine product should say", body)
        self.assertIn("B4-6718", body)

    def test_no_genuine_line_when_nothing_found(self):
        _, body, _ = answer("B4-4561 Ibucap Cold & Flu Syrup", ROWS, name_rows=[])
        self.assertNotIn("What the genuine product should say", body)

    def test_brand_as_company_is_not_repeated(self):
        from nafdac_task import real_line
        line = real_line([{"nafdac_number": "B4-6718", "product": "Ibucap Cold & Flu Syrup", "manufacturer": "Ibucap"}], "B4-4561")
        self.assertIn("**B4-6718**,", line)
        self.assertNotIn("(Ibucap)", line)

class LookAlikeNameTest(unittest.TestCase):
    def test_partial_name_is_not_a_clean_match(self):
        self.assertEqual(answer("B4-4561 Flu", ROWS)[0], "Check the spelling on the pack")

    def test_look_alike_spelling_is_not_a_clean_match(self):
        title, body, _ = answer("B4-4561 Flu-Coff Tablets", ROWS)
        self.assertEqual(title, "Check the spelling on the pack")
        self.assertIn("look-alike", body)

    def test_brand_only_still_matches(self):
        self.assertEqual(answer("B4-4561 Flu-Cof", ROWS)[0], "Matches NAFDAC's record")
        self.assertEqual(answer("B4-6718 Ibucap", ROWS)[0], "Matches NAFDAC's record")

    def test_different_product_still_warns(self):
        self.assertEqual(answer("B4-4561 Ibucap Cold & Flu Syrup", ROWS)[0], "Warning: details don't match")


class CacheTest(unittest.TestCase):
    def test_repeat_search_uses_cache_and_failures_are_not_cached(self):
        import greenbook
        calls = []
        real = greenbook._fetch
        def fake(term, length, timeout):
            calls.append(term)
            if term == "boom":
                raise OSError("NAFDAC down")
            return [{"NAFDAC": "B4-4561"}]
        greenbook._fetch = fake
        try:
            greenbook._cache.clear()
            greenbook.search("B4-4561"); greenbook.search("b4-4561 ")
            self.assertEqual(calls, ["B4-4561"])
            for _ in range(2):
                with self.assertRaises(OSError):
                    greenbook.search("boom")
            self.assertEqual(calls.count("boom"), 2)
        finally:
            greenbook._fetch = real
            greenbook._cache.clear()


class BatchTest(unittest.TestCase):
    def test_several_packs_in_one_message(self):
        title, body, _ = answer("B4-4561 Flu-Cof tablet\nB4-4561 Ibucap Cold & Flu Syrup\nA9-0000 Panadol", ROWS)
        self.assertEqual(title, "Checked 3 packs")
        self.assertIn("Matches", body)
        self.assertIn("Doesn't match", body)
        self.assertIn("Not in online Greenbook", body)

    def test_single_pack_unchanged(self):
        self.assertEqual(answer("B4-4561 Flu-Cof tablet", ROWS)[0], "Matches NAFDAC's record")


class NonDrugGuardTest(unittest.TestCase):
    def test_cosmetic_not_in_register_gets_honest_message(self):
        title, body, _ = answer("A1-1234 Glow skin lightening cream", ROWS)
        self.assertEqual(title, "Authentick checks medicines for now")
        self.assertIn("cosmetics and food are next", body)

    def test_food_without_number_gets_guard_not_help(self):
        self.assertEqual(answer("is this noodles real?", ROWS)[0], "Authentick checks medicines for now")

    def test_registered_medicine_is_still_checked(self):
        # A real number is always looked up first; the guard never hides a found medicine.
        title, _, _ = answer("B4-4561 Flu-Cof tablet food supplement", ROWS)
        self.assertNotEqual(title, "Authentick checks medicines for now")  # the real number was looked up and compared

    def test_medicine_forms_do_not_trigger_guard(self):
        for q in ("A9-0000 Zinc cream", "A9-0000 Calamine lotion", "A9-0000 Oral Rehydration Salt",
                  "A9-0000 Ketoconazole shampoo"):
            self.assertEqual(answer(q, ROWS)[0], "Not in NAFDAC's online Greenbook", q)

    def test_food_supplement_is_treated_as_medicine(self):
        # Many supplements are registered by NAFDAC alongside medicines: never turn them away.
        self.assertEqual(answer("A4-4652 multivitamin food supplement", ROWS)[0], "Not in NAFDAC's online Greenbook")

    def test_plain_unknown_number_unchanged(self):
        self.assertEqual(answer("A9-0000 Panadol", ROWS)[0], "Not in NAFDAC's online Greenbook")


if __name__ == "__main__":
    unittest.main(verbosity=2)
