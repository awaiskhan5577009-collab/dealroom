"""Planted problems plus a clean control. Run: python3 pipeline/test_risks.py"""
import json, os, sqlite3, tempfile, unittest, zlib
import risks

def workbook(*sheets):
    return "\n".join("## " + name + "\n" + "\n".join(" | ".join(map(str, r)) for r in rows) for name, rows in sheets)

HEAD = ["Vendor Name (text)", "Invoice Number (text)", "Payment Date (date)", "Bank Reference (text)", "Payment Amount (number)", "Description (text)"]

def make_db(folder, documents):
    path = os.path.join(folder, "docs.db")
    db = sqlite3.connect(path)
    db.execute("create table docs(id integer primary key, deal, path, type, md5, texthash, text blob)")
    for i, (name, text) in enumerate(documents):
        db.execute("insert into docs values(?,?,?,?,?,?,?)",
                   (i, "deal", name, name.rsplit(".", 1)[-1], str(hash(text)), str(hash(text)), zlib.compress(text.encode())))
    db.commit(); db.close()
    return path

def ledger(*rows):
    return workbook(("AP Detail", [HEAD, *rows]))

class Planted(unittest.TestCase):
    def run_on(self, *documents):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = make_db(self.tmp.name, documents)
        return risks.run(self.db)[0]

    def test_clean_control_raises_nothing(self):
        leads = self.run_on(("a.xlsx", ledger(
            ["Acme", "INV-1001", "2024-01-05", "W1", 5000, "January retainer"],
            ["Acme", "INV-1002", "2024-01-05", "W2", 5000, "January retainer"],   # different bill
            ["Acme", "INV-2000", "2024-02-05", "W3", 900, "Part A"],
            ["Acme", "INV-2000", "2024-02-05", "W3", 900, "Part B"])),            # two lines of one invoice
            ("policy.docx", "Warning letter policy: losses are disclosed even when no accrual is recorded."))
        self.assertEqual(leads, [])

    def test_honoraria_only_from_dated_payments(self):
        head = ["Payment_Category (text)", "Payment_Date (date)", "Payment_Amount_USD (currency)"]
        summary = [["Payment_Category (text)", "Payment_Amount_USD (currency)"], ["Honoraria", 2900000]]
        self.assertEqual(self.run_on(("s.xlsx", workbook(("Summary", summary)))), [])
        leads = self.run_on(("l.xlsx", workbook(("Ledger", [head, ["Honoraria", "2024-01-05", 90000]]))))
        self.assertEqual([l["check"] for l in leads], ["speaker"])

    def test_same_invoice_paid_twice_is_corroborated(self):
        leads = self.run_on(("a.xlsx", ledger(["Acme", "INV-7777", "2024-01-05", "W1", 5000, "Services"],
                                              ["Acme", "INV-7777", "2024-01-06", "W2", 5000, "Services"])))
        self.assertEqual([(l["check"], l["status"]) for l in leads], [("duplicate", "corroborated")])

    def test_investigation_with_nothing_accrued(self):
        leads = self.run_on(("note.docx", "Civil investigative demand CID No. 22-ABC-1234. No loss contingency has been accrued."))
        self.assertEqual([l["check"] for l in leads], ["accrual"])

    def test_reserve_short_of_exposure(self):
        leads = self.run_on(("r.xlsx", workbook(("Reserves", [["Matter (text)", "Exposure USDm (number)", "Booked Reserve USDm (number)"],
                                                              ["State audit", 20, 5]]))))
        self.assertEqual([(l["check"], l["impact"]) for l in leads], [("reserve", 15e6)])

    def test_rounds_are_saved_and_reproducible(self):
        self.run_on(("a.xlsx", ledger(["Acme", "INV-7777", "2024-01-05", "W1", 5000, "Services"],
                                      ["Acme", "INV-7777", "2024-01-06", "W2", 5000, "Services"])))
        manifest, _ = risks.main(self.db, self.tmp.name)
        self.assertTrue(os.path.exists(os.path.join(self.tmp.name, "risk_runs", manifest["run_id"], "round-1.json")))
        self.assertTrue(risks.verify(self.db, self.tmp.name)[0])
        sqlite3.connect(self.db, isolation_level=None).execute("update docs set md5='changed'")
        self.assertFalse(risks.verify(self.db, self.tmp.name)[0])   # changed input is reported, not silently accepted

if __name__ == "__main__":
    unittest.main()
