"""Tests for linking workbook cross-references to documents. Run: python3 pipeline/test_xrefs.py"""
import os, sqlite3, sys, unittest, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xrefs as x

MTA = """Master Transfer Agreement for Europe and Competitor Programs
Table of Contents
1.  Schedule 2.1(a) — Transferred Companies
2.  Schedule 5.12 — Transition Credit Facility Documentation
3.  Exhibit C — Form of Transition Credit Facility Agreement
Section 2.1(b) Cash Consideration
The cash consideration payable by Buyer for the transfer of the Transferred Entities shall be $1.00 and is paid at the Carve-Out Closing by wire.
Section 2.1(c) Transition Credit Facility
The consideration includes the Transition Credit Facility described in Schedule 5.12 and Exhibit C attached to this Agreement as a form of facility.
Schedule 2.1(a) — Transferred Companies
The Transferred Companies are listed below and are transferred to Buyer at the Carve-Out Closing as described in the agreement.
Schedule 5.12 — Transition Credit Facility Documentation
The facility documents are the credit agreement, the security documents and the closing certificates described in this schedule in full.
Exhibit C — Form of Transition Credit Facility Agreement
This form of agreement is the Transition Credit Facility Agreement that the parties will sign at the Carve-Out Closing as agreed.
"""
MERGER = "Agreement and Plan of Merger\nSection 6.8 Debt Cooperation\nThe Company shall cooperate with the Buyer in connection with the arrangement of debt financing for the merger as required."

def deal():
    db = sqlite3.connect(":memory:")
    db.execute("create table docs(id integer primary key, deal, path, name, type, text blob)")
    base = "diligence/d1/documents/1.0 Transaction Documents/1.1 Executed/"
    rows = [(1, base + "master-transfer-agreement-europe-carve-out.docx", MTA, "docx"),
            (2, base + "agreement-and-plan-of-merger-project-meadowlark.docx", MERGER, "docx"),
            (3, base + "master-transfer-agreement-schedule-2-1-a-transferred-companies.xlsx", "", "xlsx"),
            (4, base + "master-transfer-agreement-schedule-2-1-b-transferred-assets.xlsx", "", "xlsx"),
            (5, base + "master-transfer-agreement-ip-cross-license-and-trademark-schedule.docx", "Section 9 Term\nThe licences run for ten years from the Carve-Out Closing unless ended earlier under this schedule.", "docx"),
            (6, "diligence/d1/documents/9.0 Other/fy2023-revenue-summary.xlsx", "", "xlsx")]
    for i, path, text, t in rows:
        db.execute("insert into docs values (?,?,?,?,?,?)", (i, "d1", path, os.path.basename(path), t, zlib.compress(text.encode())))
    return x.Deal(db, "d1")

class Parsing(unittest.TestCase):
    def test_plain_references(self):
        self.assertEqual([(r[0], r[1], r[2]) for r in x.references("Section 2.1(b); Schedule 5.12 / Exhibit C")],
                         [("Section 2.1(b)", "Section", "2.1(b)"), ("Schedule 5.12", "Schedule", "5.12"), ("Exhibit C", "Exhibit", "C")])
    def test_qualifier(self):
        r = x.references("Merger Agreement Section 6.08")[0]
        self.assertEqual((r[0], r[3]), ("Merger Agreement Section 6.08", "Merger Agreement"))
        self.assertEqual(x.references("Section 4.3")[0][3], None)
        self.assertEqual(x.references("IP Cross-License Schedule §9")[0][3], "IP Cross-License Schedule")
    def test_title_before_a_dash_is_the_qualifier(self):
        r = x.references("Merger Agreement — Section 6.08")[0]
        self.assertEqual((r[0], r[3]), ("Merger Agreement Section 6.08", "Merger Agreement"))
    def test_a_named_agreement_is_a_document_reference(self):
        r = x.references("Master Transfer Agreement dated July 1, 2024")
        self.assertEqual([(a[1], a[3]) for a in r], [("document", "Master Transfer Agreement")])
    def test_prose_is_not_a_reference(self):
        self.assertEqual(x.references("see the Section of the Agreement"), [])
        self.assertEqual(x.references("Section Header"), [])
        self.assertEqual(x.references("Consent-right counterparty under JV agreement"), [])
    def test_id_tokens(self):
        self.assertEqual(x.id_tokens("2.1(a)(i)"), ("2", "1", "a", "i"))
        self.assertEqual(x.id_tokens("6.08"), ("6", "8"))
        self.assertEqual(x.id_tokens("M-3"), ("m", "3"))

class Linking(unittest.TestCase):
    def setUp(self):
        self.d = deal(); self.wb = self.d.docs[3]
    def go(self, text, doc=None):
        r = x.references(text)[0]
        return x.link(self.d, doc or self.wb, r[0], r[1], r[2], r[3], {})
    def test_parent_agreement_and_real_heading_beat_the_table_of_contents(self):
        t = self.go("Section 2.1(b)")
        self.assertEqual((t[0], t[5]), (1, "exact"))
        self.assertTrue(t[3].startswith("Section 2.1(b) Cash Consideration"))
        self.assertEqual(self.d.lines(1)[t[2] - 1].strip(), t[3])
    def test_exhibit_and_schedule_inside_the_parent(self):
        self.assertEqual(self.go("Exhibit C")[3][:9], "Exhibit C"); self.assertEqual(self.go("Exhibit C")[0], 1)
        t = self.go("Schedule 5.12"); self.assertEqual((t[0], t[5]), (1, "exact"))
    def test_schedule_file_by_name(self):
        t = self.go("Schedule 2.1(b)(i)")
        self.assertEqual((t[0], t[5]), (4, "file"))
        self.assertIn("matched as schedule 2.1.b", t[6])
    def test_the_workbook_itself(self):
        self.assertEqual(self.go("Schedule 2.1(a)(ii)")[5], "self")
    def test_named_agreement_with_zero_padded_section(self):
        t = self.go("Merger Agreement Section 6.08")
        self.assertEqual((t[0], t[5]), (2, "exact")); self.assertEqual(t[3], "Section 6.8 Debt Cooperation")
    def test_named_agreement_without_the_section(self):
        t = self.go("Merger Agreement Section 99")
        self.assertEqual((t[0], t[5]), (2, "document"))
    def test_agreement_dated(self):
        self.assertEqual(self.go("Master Transfer Agreement dated July 1, 2024")[0], 1)       # the main agreement, not a schedule
    def test_cross_license_schedule(self):
        t = self.go("IP Cross-License Schedule §9"); self.assertEqual((t[0], t[5]), (5, "exact"))
    def test_no_parent_means_no_link_for_an_unqualified_section(self):
        t = self.go("Section 2.1(b)", self.d.docs[6])
        self.assertEqual((t[0], t[5]), (None, "none")); self.assertIn("no parent", t[6])
    def test_a_tax_code_section_is_not_a_document(self):
        for t in ("Section 174", "Section 382", "Section 163(j)", "Section 280C", "Section 409A"):
            r = self.go(t); self.assertEqual((r[0], r[5]), (None, "statute"), t)
        self.assertEqual(self.go("Section 2.1(b)")[5], "exact")           # an agreement section has a dot
    def test_this_agreement_means_the_parent(self):
        t = self.go("this Agreement Section 2.1(b)"); self.assertEqual((t[0], t[5]), (1, "exact"))
    def test_unknown_document(self):
        self.assertEqual(self.go("Credit Agreement Section 2.1")[5], "none")

if __name__ == "__main__":
    unittest.main()
