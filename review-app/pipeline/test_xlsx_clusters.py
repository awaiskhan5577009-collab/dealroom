"""Tests for grouping workbooks by company and year. Run: python3 pipeline/test_xlsx_clusters.py"""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xlsx_clusters as x

class Names(unittest.TestCase):
    def test_suffix_variants(self):
        got = x.names_in("Notice to Sentinel Cloud India Private Limited and Foo Pte Ltd, plus Bar Pte. Ltd. and Acme Holdings, Inc.")
        self.assertEqual(got, ["Sentinel Cloud India Private Limited", "Foo Pte Ltd", "Bar Pte. Ltd.", "Acme Holdings, Inc."])
    def test_leading_role_words_are_dropped(self):
        self.assertEqual(x.names_in("Sent to Tenant Acme Holdings, Inc. today"), ["Acme Holdings, Inc."])
    def test_generic_names_are_dropped(self):
        self.assertEqual(x.names_in("Each Delaware Corporation and Real Vendor, LLC"), ["Real Vendor, LLC"])
    def test_company_from_file_name(self):
        self.assertEqual(x.name_from_file("sentinel-cloud-india-private-limited-mca-extract.xlsx"), "Sentinel Cloud India Private Limited")
        self.assertEqual(x.name_from_file("sentinel-cloud-singapore-pte-ltd-acra-profile.xlsx"), "Sentinel Cloud Singapore Pte Ltd")
        self.assertIsNone(x.name_from_file("common-stock-transfer-ledger.xlsx"))

class Years(unittest.TestCase):
    def test_file_name_year_wins_and_takes_the_latest(self):
        self.assertEqual(x.year_of("fy2022-vs-fy2023-summary.xlsx", "dates 2019 2019"), (2023, "file name"))
        self.assertEqual(x.year_of("q2-2023-receipts.xlsx", ""), (2023, "file name"))
    def test_years_outside_2015_to_2025_are_ignored(self):
        self.assertEqual(x.year_of("lease-expiring-2033.xlsx", "Dated 2023-07-31. Expires 2033-01-01. Founded 1989. 2023-08-01"), (2023, "dates in the workbook"))
        self.assertEqual(x.year_of("lease-2033.xlsx", "Founded 1989, expires 2033"), (None, ""))
    def test_text_year_is_the_most_common(self):
        self.assertEqual(x.year_of("register.xlsx", "2022-01-01 2023-02-02 2023-03-03 FY2023 Revenue 2,023,000"), (2023, "dates in the workbook"))
    def test_amounts_are_not_years(self):
        self.assertEqual(x.year_of("register.xlsx", "Total $2,023,000 and 1,2023 and 12.2023"), (None, ""))

class Families(unittest.TestCase):
    def test_three_names_with_one_first_word_are_a_group(self):
        keys = ["cottonwood retail", "cottonwood companies", "cottonwood specialty", "pacific crest", "pacific forum"]
        fam = x.families(keys, {})
        self.assertEqual({fam[k] for k in keys[:3]}, {"cottonwood"})
        self.assertEqual({fam[k] for k in keys[3:]}, {None})        # two names are not enough to call a group

class Grouping(unittest.TestCase):
    BOOKS = [dict(doc=i, deal="d", company=("cottonwood|group" if k.startswith("cottonwood") else k), company_label=("Cottonwood (group)" if k.startswith("cottonwood") else k.title()),
                  key=k, label=k.title(), company_source="names in the workbook", year=y)
             for i, (k, y) in enumerate([("cottonwood retail", 2024), ("cottonwood companies", 2024), ("cottonwood retail", 2024), ("pacific crest", 2024), ("cottonwood retail", 2023)])]
    def test_merged(self):
        g = x.group_books(self.BOOKS, merge=True)
        self.assertEqual([(c["company_label"], c["year"], c["workbooks"]) for c in g], [("Cottonwood (group)", 2024, 3), ("Cottonwood (group)", 2023, 1), ("Pacific Crest", 2024, 1)])      # ties by name
    def test_each_name_alone(self):
        g = x.group_books(self.BOOKS, merge=False)
        self.assertEqual([(c["company_label"], c["year"], c["workbooks"]) for c in g][:2], [("Cottonwood Retail", 2024, 2), ("Cottonwood Companies", 2024, 1)])
        self.assertEqual(len(g), 4)
    def test_one_deal(self):
        self.assertEqual(x.group_books(self.BOOKS, deal="other"), [])

if __name__ == "__main__":
    unittest.main(verbosity=1)
