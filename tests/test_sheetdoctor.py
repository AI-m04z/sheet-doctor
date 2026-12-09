import unittest

import pandas as pd

from sheetdoctor.audit import audit
from sheetdoctor.clean import clean


def messy():
    return pd.DataFrame({
        "Order ID ": ["A1", "A2", "A2", "", "A1", "A5"],
        "City": ["Cairo", "cairo ", "CAIRO", "", "Cairo", "Giza "],
        "Order Date": ["2026-11-03", "05/11/2026", "12 Nov 2026", "",
                       "2026-11-03", "2026-11-14"],
        "Amount": ["1,250.00", "480", "480", "", "1,250.00", "240"],
    })


class AuditTests(unittest.TestCase):
    def test_finds_duplicates_whitespace_and_number_text(self):
        rules = {f["rule"] for f in audit(messy())}
        self.assertIn("duplicate_rows", rules)
        self.assertIn("whitespace", rules)
        self.assertIn("number_as_text", rules)
        self.assertIn("inconsistent_categories", rules)
        self.assertIn("blank_rows", rules)

    def test_mixed_date_formats_reported(self):
        findings = {f["rule"]: f for f in audit(messy())}
        self.assertIn("mixed_date_formats", findings)
        self.assertGreaterEqual(findings["mixed_date_formats"]["count"], 3)

    def test_clean_data_is_quiet(self):
        tidy = pd.DataFrame({"a": [1, 2, 3], "b": ["x", "y", "z"]})
        self.assertEqual(audit(tidy), [])


class CleanTests(unittest.TestCase):
    def setUp(self):
        self.cleaned, self.changes, self.stats = clean(messy())

    def test_headers_snake_cased(self):
        self.assertIn("order_id", self.cleaned.columns)

    def test_duplicates_and_blank_rows_dropped(self):
        self.assertEqual(self.stats["rows_in"], 6)
        self.assertEqual(self.stats["rows_out"], 4)

    def test_amounts_become_numbers(self):
        self.assertTrue(pd.api.types.is_numeric_dtype(self.cleaned["amount"]))
        self.assertEqual(self.cleaned["amount"].iloc[0], 1250)

    def test_dates_normalised_to_iso(self):
        self.assertEqual(list(self.cleaned["order_date"].head(2)),
                         ["2026-11-03", "2026-11-05"])

    def test_city_variants_merged(self):
        self.assertEqual(set(self.cleaned["city"].str.casefold()),
                         {"cairo", "giza"})

    def test_every_change_is_logged(self):
        self.assertGreater(len(self.changes), 0)
        self.assertTrue({"rule", "sheet_row", "column", "before", "after"}
                        .issubset(self.changes.columns))
        self.assertIn("date_to_iso", set(self.changes["rule"]))


if __name__ == "__main__":
    unittest.main()
