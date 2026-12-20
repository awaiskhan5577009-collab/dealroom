"""Tests for the agent-readable Excel group export. Run: python3 pipeline/test_export_clusters.py"""
import json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import export_clusters as e

class Export(unittest.TestCase):
    def test_slug(self):
        self.assertEqual(e.slug("Kestrel E&P Operating LLC"), "kestrel-e-p-operating-llc")
        self.assertEqual(e.slug(None), "no-company")
        self.assertEqual(e.slug("Cottonwood (group)"), "cottonwood-group")
    def test_file_names_are_unique(self):
        groups = [dict(company_label="Acme", year=2023), dict(company_label="Acme", year=2023), dict(company_label="Acme", year=None)]
        self.assertEqual(e.file_names(groups), ["acme-2023.json", "acme-2023-2.json", "acme-unknown-year.json"])
    def test_group_file_is_valid_json_with_one_workbook_per_line(self):
        wbs = [{"doc_id": i, "file_name": f"w{i}.xlsx", "sheets": []} for i in range(3)]
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "g.json")
            e.write_group(p, {"deal": "d", "company": "Acme", "workbook_count": 3}, wbs)
            doc = json.load(open(p))
            self.assertEqual([w["doc_id"] for w in doc["workbooks"]], [0, 1, 2])
            lines = [l for l in open(p).read().split("\n") if l.startswith('  {"doc_id"')]
            self.assertEqual(len(lines), 3)
    def test_deal_file_is_valid_json_with_one_group_per_line(self):
        groups = [{"company": "A", "year": 2023, "workbooks": [{"doc_id": 1}]}, {"company": "B", "year": 2024, "workbooks": []}]
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "deal.json")
            e.write_deal_file(p, {"deal": "x", "group_count": 2}, groups)
            self.assertEqual([g["company"] for g in json.load(open(p))["groups"]], ["A", "B"])
            self.assertEqual(len([l for l in open(p).read().split("\n") if l.startswith('  {"company"')]), 2)
    def test_name_key(self):
        self.assertEqual(e.name_key("Meridian Studios LLC"), "meridian studios")
        self.assertEqual(e.name_key("Meridian Studios, LLC"), "meridian studios")
        self.assertEqual(e.name_key("Aurora Merger Sub, Inc."), "aurora merger sub")
        self.assertIsNone(e.name_key(None))
    def _index(self):
        books = [dict(deal="a", doc=1, label="Acme Corp.", year=2023), dict(deal="a", doc=2, label="Acme Corp.", year=2024), dict(deal="a", doc=3, label="Solo LLC", year=2023),
                 dict(deal="b", doc=4, label="Acme, Corp", year=2022), dict(deal="b", doc=5, label=None, year=2022)]
        files = {("a", 1): "acme-2023.json", ("a", 2): "acme-2024.json", ("a", 3): "solo-2023.json", ("b", 4): "acme-2022.json", ("b", 5): "x.json"}
        return e.company_index(books, files, "/out", {"a": {"acme": "deal_party"}, "b": {}})
    def test_company_hashmap_finds_a_duplicate_in_another_deal(self):
        table, involved = self._index()
        acme = table["acme"]
        self.assertEqual((acme["deal_count"], acme["duplicates_in_other_deals"], acme["total_workbooks"]), (2, 1, 3))
        self.assertEqual(acme["deals"]["a"]["group_files"], ["/out/a/acme-2023.json", "/out/a/acme-2024.json"])
        self.assertEqual(acme["deals"]["b"]["deal_file"], "/out/b.json")
        self.assertEqual(table["solo"]["duplicates_in_other_deals"], 0)
        self.assertNotIn(None, table)
        self.assertEqual(list(table)[0], "acme")            # names in more than one deal come first
    def test_involved_companies_carry_duplicate_counts_and_paths(self):
        _, involved = self._index()
        a = {c["name_key"]: c for c in involved["a"]}["acme"]
        self.assertEqual((a["group_count"], a["duplicates"]["groups_in_this_deal"], a["duplicates"]["duplicate_groups_in_this_deal"]), (2, 2, 1))
        self.assertEqual(a["duplicates"]["also_in_other_deals"], 1)
        self.assertEqual(a["duplicates"]["other_deals"], [{"deal": "b", "path": "/out/b.json", "workbooks": 1, "groups": 1}])
        self.assertEqual(a["role_in_knowledge_graph"], "deal_party")
        b = {c["name_key"]: c for c in involved["b"]}["acme"]
        self.assertEqual(b["duplicates"]["other_deals"][0]["deal"], "a")
        self.assertEqual({c["name_key"] for c in involved["a"]}, {"acme", "solo"})
    def test_deal_summary_text(self):
        books = [dict(deal="a", doc=1, label="Acme Corp.", year=2023), dict(deal="a", doc=2, label=None, year=2024)]
        _, involved = self._index()
        s = e.deal_summary("a", books, involved["a"], {"groups": 3, "sheets": 20, "rows": 100, "formulas": 5})
        self.assertEqual((s["workbooks"], s["workbooks_without_company"], s["main_company"]), (2, 1, "Acme Corp."))
        self.assertIn("also appear in other deals (Acme Corp.)", s["summary_text"])
    def test_hashmap_file_is_valid_json_with_one_company_per_line(self):
        table, _ = self._index()
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "company_index.json"); e.write_hashmap(p, {"about": "x"}, table)
            self.assertEqual(set(json.load(open(p))["companies"]), {"acme", "solo"})
            self.assertEqual(len([l for l in open(p).read().split("\n") if l.startswith('  "')]), 2)
    def test_deal_file_with_sections(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "deal.json")
            e.write_deal_file(p, {"deal": "x"}, [{"company": "G"}], {"involved_companies": [{"name": "A"}, {"name": "B"}]})
            doc = json.load(open(p))
            self.assertEqual([c["name"] for c in doc["involved_companies"]], ["A", "B"]); self.assertEqual(doc["groups"], [{"company": "G"}])
    def test_empty_group(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "g.json"); e.write_group(p, {"deal": "d"}, [])
            self.assertEqual(json.load(open(p))["workbooks"], [])

if __name__ == "__main__":
    unittest.main()
