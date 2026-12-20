"""Tests for clustering a folder's files by shared name phrase and summarising a cluster. Run: python3 pipeline/test_folder_clusters.py"""
import json, os, sys, unittest, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import folder_clusters as fc

def ws(*names): return {i: fc.words(n) for i, n in enumerate(names)}

class Clustering(unittest.TestCase):
    def test_a_shared_phrase_is_a_cluster_named_by_the_longest_common_phrase(self):
        files = ws("master-transfer-agreement-europe.docx", "master-transfer-agreement-schedule-1-1-sites.xlsx", "master-transfer-agreement-schedule-2-1-a.xlsx", "unrelated-board-notes.docx")
        clusters, left = fc.cluster_files(files)
        self.assertEqual([(" ".join(p), ids) for p, ids in clusters], [("master transfer agreement", [0, 1, 2])])
        self.assertEqual(left, [3])
    def test_a_generic_word_alone_is_not_a_cluster(self):
        clusters, left = fc.cluster_files(ws("alpha-agreement.docx", "bravo-agreement.docx", "charlie-agreement.docx"))
        self.assertEqual(clusters, []); self.assertEqual(left, [0, 1, 2])
    def test_bigger_groups_win_over_longer_unique_phrases(self):
        files = ws(*[f"indemnification-agreement-person-{i}.docx" for i in range(5)], "indemnification-agreement-person-0-amendment.docx")
        clusters, _ = fc.cluster_files(files)
        self.assertEqual(" ".join(clusters[0][0]), "indemnification agreement person"); self.assertEqual(len(clusters[0][1]), 6)
    def test_sub_clusters_split_a_phrase_by_a_further_content_word(self):
        names = [f"{k}-committee-minutes-{m}-2022.docx" for k in ("audit", "compensation") for m in ("january", "april", "may", "june")]
        files = ws(*names)
        top, _ = fc.cluster_files(files)
        self.assertEqual(" ".join(top[0][0]), "committee minutes"); self.assertEqual(len(top[0][1]), 8)
        sub, _ = fc.cluster_files(files, min_files=3, must_contain=top[0][0])
        self.assertEqual(sorted(" ".join(p) for p, _ in sub), ["audit committee minutes", "compensation committee minutes"])
    def test_a_month_alone_does_not_make_a_sub_cluster(self):
        files = ws(*[f"board-minutes-{m}-{d}.docx" for m in ("august", "july") for d in (1, 2, 3)])
        top, _ = fc.cluster_files(files)
        sub, _ = fc.cluster_files(files, min_files=3, must_contain=top[0][0])
        self.assertEqual(sub, [])
    def test_the_phrase_common_to_every_file_of_a_folder(self):
        self.assertEqual(fc.common_phrase(ws("kestrel-lease-one.docx", "kestrel-lease-two.docx", "kestrel-lease-three.xlsx")), ("kestrel", "lease"))
        self.assertEqual(fc.common_phrase(ws("alpha-one.docx", "beta-two.docx")), ())
    def test_slug(self):
        self.assertEqual(fc.slug("1.1 Executed Merger and Carve-Out Agreements"), "1-1-executed-merger-and-carve-out-agreements")

class Reading(unittest.TestCase):
    def test_dates_in_names(self):
        self.assertEqual(fc.date_of_name("audit-committee-minutes-april-28-2022-q1-review.docx"), "2022-04-28")
        self.assertEqual(fc.date_of_name("report-2023-07-31.xlsx"), "2023-07-31")
        self.assertEqual(fc.date_of_name("fy2023-budget-2023.docx"), "2023")
        self.assertIsNone(fc.date_of_name("notes.docx"))
    def test_money_value(self):
        self.assertEqual(fc.money_value("$572.0 million"), 572e6); self.assertEqual(fc.money_value("$1,500"), 1500.0); self.assertEqual(fc.money_value("$2.5B"), 2.5e9)
    def doc(self, i, text, name="a.docx"):
        return fc.features((i, f"x/{name}", name, "docx", zlib.compress(text.encode()), json.dumps({"images": 2, "chars": len(text), "lines": 9})), {})
    TEXT = ("MASTER AGREEMENT\nSection 2.1(b) Cash Consideration\nThe cash consideration payable by Buyer shall be $1.00 and the facility is $200,000,000 at 5.5% interest for 12 months.\n"
            "Figure 3: Transfer perimeter\nThe Seller, Prairie Aerostructures Holdings, Inc., transfers 1,386,412 shares to Acme Corp. at closing as agreed in this contract.\n")
    def test_features(self):
        f = self.doc(1, self.TEXT)
        kinds = {(n["kind"], n["text"]) for n in f["numbers"]}
        self.assertIn(("money", "$200,000,000"), kinds); self.assertIn(("percent", "5.5%"), kinds); self.assertIn(("quantity", "12 months"), kinds); self.assertIn(("quantity", "1,386,412 shares"), kinds)
        self.assertEqual([h for _, h in f["headings"]][:2], ["MASTER AGREEMENT", "Section 2.1(b) Cash Consideration"])
        self.assertEqual(f["figures"][0][1][:8], "Figure 3"); self.assertEqual(f["images"], 2)
        self.assertIn("Prairie Aerostructures Holdings, Inc.", f["companies"])
    def test_a_workbook_has_words_and_names_but_no_sentences(self):
        f = fc.features((2, "x/w.xlsx", "w.xlsx", "xlsx", zlib.compress(b"Acme Holdings, Inc. | consideration | consideration | consideration"), "{}"), {})
        self.assertEqual(f["sentences"], {}); self.assertEqual(f["terms"]["consideration"], 3); self.assertIn("Acme Holdings, Inc.", f["companies"])

class Summary(unittest.TestCase):
    def feats(self):
        shared = "The Seller shall pay the amount due to the Buyer within thirty days of the closing date under this agreement."
        out = {}
        for i in (1, 2, 3):
            text = f"AGREEMENT {i}\nSection 1 Payment\n{shared}\nA payment of ${i}00,000 is due and the rate is 4%.\nOnly document {i} mentions the unique{i}word{i}word{i}word.\n"
            out[i] = fc.features((i, f"x/agreement-{i}.docx", f"agreement-{i}.docx", "docx", zlib.compress(text.encode()), "{}"), {i: [dict(index=0, rows=5, columns=3, header=["Party", "Amount", "Date"], sample=[["A", "1", "2"]], context="Payment table")]})
        return out
    def test_similarities_differences_numbers_tables_and_links(self):
        s = fc.summarize("d", "1.0 Folder", ("agreement",), [1, 2, 3], self.feats(), {})
        self.assertEqual(s["member_count"], 3); self.assertEqual(s["cluster_slug"], "agreement")
        self.assertEqual([x["documents"] for x in s["similarities"]["sentences"]][:1], [3])
        self.assertIn("Section 1 Payment", [h["heading"] for h in s["similarities"]["headings"]])
        self.assertEqual({n["text"] for n in s["similarities"]["numbers"]}, {"4%"})                   # the only number in all three documents
        only = {d["doc_id"]: d["only_in_this_document"]["numbers"] for d in s["differences"]["per_document"]}
        self.assertEqual(only[2], ["$200,000"])
        self.assertEqual(s["numbers"]["dollar_range"], ["$100,000", "$300,000"])
        self.assertEqual(s["tables"]["count"], 3); self.assertEqual(s["tables"]["layouts_repeated_across_documents"][0]["documents"], 3)
        link = s["similarities"]["sentences"][0]["link"]; self.assertTrue(link["preview"].startswith("http://localhost:8765/view/")); self.assertIn("line", link)
        self.assertIn("share the phrase “agreement”", s["summary"]["text"]); self.assertEqual(s["id"], "d/1-0-folder/agreement")
        self.assertIn("no model", s["summary"]["method"])
    def test_workbooks_get_sheets_and_formulas(self):
        f = fc.features((9, "x/w.xlsx", "w.xlsx", "xlsx", zlib.compress(b"x"), "{}"), {})
        f2 = fc.features((10, "x/w2.xlsx", "w2.xlsx", "xlsx", zlib.compress(b"x"), "{}"), {})
        info = lambda i: dict(sheets=[dict(index=0, name="Cover", rows=3, columns=2, headers=["Field", "Value"], formulas=1, differs=0)], formula_status={"ok": 1},
                              formulas=[dict(sheet="Cover", sheet_index=0, cell="B2", formula="=A1+1", status="ok", result="2")], cited=[(14, 5)])
        s = fc.summarize("d", "f", ("w", "book"), [9, 10], {9: f, 10: f2}, {9: info(9), 10: info(10)})
        self.assertEqual(s["excel"]["workbooks"], 2); self.assertEqual(s["excel"]["formulas"], 2)
        self.assertEqual(s["similarities"]["sheet_names"][0], {"name": "Cover", "workbooks": 2})
        self.assertIn("sheet_api", s["excel"]["workbook_details"][0]["formulas"][0]["link"])
        self.assertEqual(s["excel"]["documents_cited_by_cells"][0]["doc_id"], 14)

if __name__ == "__main__":
    unittest.main()
