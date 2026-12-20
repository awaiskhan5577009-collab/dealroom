"""Tests for the spreadsheet reader, formula checks and index. Run: python3 pipeline/test_sheets.py"""
import io, os, sqlite3, sys, tempfile, unittest, zipfile
from xml.sax.saxutils import escape
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sheets

def xlsx(spec, tables=None):
    """spec: {sheet name: [[cell, ...], ...]}. Text starting with '=' is stored as TEXT, as in the data room. A cell
    written as ('f', text, cached) is a real formula."""
    z = io.BytesIO()
    with zipfile.ZipFile(z, "w") as f:
        names = list(spec)
        f.writestr("xl/workbook.xml", '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>'
                   + "".join(f'<sheet name="{escape(n)}" sheetId="{i + 1}" r:id="rId{i + 1}"/>' for i, n in enumerate(names)) + "</sheets></workbook>")
        f.writestr("xl/_rels/workbook.xml.rels", '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   + "".join(f'<Relationship Id="rId{i + 1}" Target="worksheets/sheet{i + 1}.xml"/>' for i in range(len(names))) + "</Relationships>")
        for i, n in enumerate(names):
            rows = ""
            for r, row in enumerate(spec[n], 1):
                cells = ""
                for c, v in enumerate(row, 1):
                    ref = f"{sheets.col_name(c)}{r}"
                    if v is None: continue
                    if isinstance(v, tuple): cells += f'<c r="{ref}"><f>{escape(v[1].lstrip("="))}</f><v>{v[2]}</v></c>'
                    elif isinstance(v, bool): cells += f'<c r="{ref}" t="b"><v>{int(v)}</v></c>'
                    elif isinstance(v, (int, float)): cells += f'<c r="{ref}"><v>{v}</v></c>'
                    else: cells += f'<c r="{ref}" t="inlineStr"><is><t>{escape(str(v))}</t></is></c>'
                rows += f'<row r="{r}">{cells}</row>'
            f.writestr(f"xl/worksheets/sheet{i + 1}.xml", f'<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>{rows}</sheetData></worksheet>')
            if tables and n in tables:
                f.writestr(f"xl/worksheets/_rels/sheet{i + 1}.xml.rels", '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="t1" Target="../tables/table1.xml"/></Relationships>')
                name, ref, cols = tables[n]
                f.writestr("xl/tables/table1.xml", f'<table xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" displayName="{name}" name="{name}" ref="{ref}"><tableColumns>'
                           + "".join(f'<tableColumn name="{c}"/>' for c in cols) + "</tableColumns></table>")
    z.seek(0)
    return z

DEMO = {
    "Cover": [["Field (text)", "Value (text)"], ["Title", "Share reconciliation"]],
    "Petition": [["Item (text)", "Shares (number)"], ["Amended petition", 1449626], ["Other", 100]],
    "Register": [["Holder (text)", "Shares (number)"], ["A", 1386412], ["B", 63214]],
    "Reconciliation": [["Line (text)", "Shares (number)", "Formula / Source (text)", "Related Tab (text)"],
                       ["A", 1449626, "=Petition!B2", "Petition"],
                       ["B", 1386412, "=SUM(Register!B2:B2)", "Register"],
                       ["C", 63214, "=B2-B3", "Reconciliation"],
                       ["D", 70000, "=B2-B3", "Register"]],
}

def run(spec, text, sheet=None, **kw):
    wb = sheets.parse_workbook(xlsx(spec, **kw))
    return sheets.evaluate(wb, wb.sheet(sheet) if sheet else wb.sheets[0], text)

class Reading(unittest.TestCase):
    def test_cells_and_header(self):
        wb = sheets.parse_workbook(xlsx(DEMO))
        s = wb.sheet("petition")
        self.assertEqual(s.get(2, 2), 1449626)
        self.assertEqual(sheets.header_row(s), 1)
        self.assertEqual(list(sheets.headers_of(s, 1).values()), ["Item", "Shares"])   # type hints are dropped

    def test_real_formula_is_kept(self):
        wb = sheets.parse_workbook(xlsx({"S": [["a", "b"], [1, ("f", "=A2*2", 2)]]}))
        self.assertEqual(wb.sheets[0].real[(2, 2)], "=A2*2")

class Evaluating(unittest.TestCase):
    def test_arithmetic_and_precedence(self):
        self.assertEqual(run({"S": [[1]]}, "=1+2*3"), 7)
        self.assertEqual(run({"S": [[1]]}, "=(1+2)*3"), 9)
        self.assertEqual(run({"S": [[1]]}, "=-2^2+10/4"), 6.5)      # as in Excel: unary minus binds tighter than ^
        self.assertEqual(run({"S": [[1]]}, "=50%"), 0.5)
    def test_ranges_and_other_sheets(self):
        self.assertEqual(run(DEMO, "=SUM(Register!B2:B3)", "Cover"), 1449626)
        self.assertEqual(run(DEMO, "='Petition'!B2-Register!B2", "Cover"), 63214)
        self.assertEqual(run(DEMO, "=COUNTA(Register!A:A)-1", "Cover"), 2)
    def test_criteria(self):
        spec = {"D": [["Name", "Amt", "Flag"], ["Acme", 10, True], ["Beta", 20, False], ["Acme", 30, True]]}
        self.assertEqual(run(spec, '=COUNTIF(A:A,"Acme")'), 2)
        self.assertEqual(run(spec, '=COUNTIF(A:A,"a*")'), 2)
        self.assertEqual(run(spec, '=SUMIFS(B:B,A:A,"Acme",C:C,TRUE)'), 40)
        self.assertEqual(run(spec, '=SUMIF(B:B,">15")'), 50)
        self.assertEqual(run(spec, '=COUNTIF(C:C,TRUE)'), 2)
    def test_lookup_if_round(self):
        spec = {"D": [["Name", "Amt"], ["Acme", 10.456], ["Beta", 20]]}
        self.assertEqual(run(spec, '=XLOOKUP("beta",A:A,B:B)'), 20)
        self.assertEqual(run(spec, '=ROUND(B2,1)'), 10.5)
        self.assertEqual(run(spec, '=IF(B2>5,"big","small")'), "big")
        self.assertEqual(run(spec, '=IFERROR(1/0,-1)'), -1)
    def test_table_reference(self):
        spec = {"T": [["Worker", "Pay"], ["a", 5], ["b", 7]]}
        self.assertEqual(run(spec, "=SUM(Staff[Pay])", tables={"T": ("Staff", "A1:B3", ["Worker", "Pay"])}), 12)
    def test_unsupported_and_errors(self):
        with self.assertRaises(sheets.Unsupported): run({"S": [[1]]}, "=LET(x,1,x)")
        with self.assertRaises(sheets.Unsupported): run({"S": [[1]]}, "=Closing_Date")
        with self.assertRaises(sheets.CalcError): run({"S": [[1]]}, "=1/0")

class Checking(unittest.TestCase):
    def analysed(self):
        wb = sheets.parse_workbook(xlsx(DEMO))
        out, edges = sheets.analyse(wb)
        return wb, {s["name"]: s for s in out}, edges
    def test_reconciliation_formulas(self):
        _, out, _ = self.analysed()
        st = {f["cell"]: f["status"] for f in out["Reconciliation"]["formulas"]}
        self.assertEqual(st["C2"], "ok"); self.assertEqual(st["C3"], "ok"); self.assertEqual(st["C4"], "ok")
        self.assertEqual(st["C5"], "differs")          # 1449626 - 1386412 = 63214, but the row says 70000
        bad = next(f for f in out["Reconciliation"]["formulas"] if f["cell"] == "C5")
        self.assertEqual(bad["against"], "70000 (70,000)")
    def test_prose_after_an_equals_sign_is_not_a_formula(self):
        wb = sheets.parse_workbook(xlsx({"S": [["a", "Formula / Source"], [1, "=Bridge calculated output less control total of 42"], [2, '=IF(A3="a b c",1,2)']]}))
        out, _ = sheets.analyse(wb)
        st = {f["cell"]: f["status"] for f in out[0]["formulas"]}
        self.assertEqual(st["B2"], "text"); self.assertNotEqual(st["B3"], "text")      # words inside quotes do not make prose
    def test_links_between_sheets(self):
        wb, _, edges = self.analysed()
        names = {(wb.sheets[a].name, wb.sheets[b].name, k) for (a, b, k) in edges}
        self.assertIn(("Reconciliation", "Petition", "formula"), names)
        self.assertIn(("Reconciliation", "Register", "formula"), names)
        self.assertIn(("Reconciliation", "Petition", "named"), names)      # from the Related Tab column
        self.assertNotIn(("Reconciliation", "Reconciliation", "named"), names)
    def test_formula_text_is_not_searched_as_data(self):
        _, out, _ = self.analysed()
        self.assertFalse([ln for ln in out["Reconciliation"]["lines"] if "SUM(" in ln])
        self.assertIn("Shares: 1449626 (1,449,626)", out["Reconciliation"]["lines"][0])

class Index(unittest.TestCase):
    def test_search_finds_sheet_and_rows(self):
        tmp = tempfile.TemporaryDirectory()
        db = sheets.connect(os.path.join(tmp.name, "s.db"))
        sheets.index_workbook(db, 7, "deal-a", 100, sheets.parse_workbook(xlsx(DEMO)))
        sheets.index_workbook(db, 8, "deal-b", 100, sheets.parse_workbook(xlsx({"Other": [["Thing", "Qty"], ["widgets", 4]]})))
        db.commit()
        orig = sheets.SHEETS_DB; sheets.SHEETS_DB = os.path.join(tmp.name, "s.db")
        try:
            res, err = sheets.search("amended petition", db=db)
            self.assertIsNone(err)
            self.assertEqual((res["hits"][0]["doc"], res["hits"][0]["sheet"]), (7, "Petition"))
            self.assertIn("<mark>", res["hits"][0]["snippet"])
            self.assertEqual(sheets.search("1,449,626", db=db)[0]["hits"][0]["doc"], 7)       # comma-formatted number
            self.assertEqual([h["doc"] for h in sheets.search("widgets", db=db)[0]["hits"]], [8])
            self.assertEqual(sheets.search("widgets", deal="deal-a", db=db)[0]["hits"], [])
            # re-indexing replaces rather than duplicates
            sheets.index_workbook(db, 7, "deal-a", 100, sheets.parse_workbook(xlsx(DEMO))); db.commit()
            self.assertEqual(db.execute("select count(*) from sheet where doc=7").fetchone()[0], 4)
            self.assertEqual(len(sheets.search("amended petition", db=db)[0]["hits"]), 1)
        finally:
            sheets.SHEETS_DB = orig; db.close(); tmp.cleanup()
    def test_stats(self):
        tmp = tempfile.TemporaryDirectory(); path = os.path.join(tmp.name, "s.db")
        db = sheets.connect(path)
        sheets.index_workbook(db, 7, "deal-a", 100, sheets.parse_workbook(xlsx(DEMO)))
        sheets.index_workbook(db, 8, "deal-b", 100, sheets.parse_workbook(xlsx({"Other": [["Thing", "Qty"], ["widgets", 4]]})))
        db.commit(); orig = sheets.SHEETS_DB; sheets.SHEETS_DB = path; sheets._stats_cache.clear()
        try:
            d = sheets.stats("", db)
            self.assertEqual((d["workbooks"], d["sheets"], d["linked_workbooks"]), (2, 5, 1))
            self.assertEqual(d["formula_status"]["ok"], 3)
            self.assertEqual({x["deal"]: x["linked_workbooks"] for x in d["deals"]}, {"deal-a": 1, "deal-b": 0})
            self.assertEqual(sum(x["n"] for x in d["sheets_per_workbook"]), 2)
            self.assertEqual(d["links"]["formula"]["workbooks"], 1)
            b = sheets.stats("deal-b", db)           # one deal: its own workbooks only, the by-deal table still lists both
            self.assertEqual((b["workbooks"], b["sheets"], b["formulas"], b["linked_workbooks"]), (1, 1, 0, 0))
            self.assertEqual(len(b["deals"]), 2)
            self.assertEqual(sheets.stats("deal-a", db)["formula_status"]["ok"], 3)
            self.assertEqual(sheets.stats("no-such-deal", db)["workbooks"], 0)
        finally:
            sheets.SHEETS_DB = orig; sheets._stats_cache.clear(); db.close(); tmp.cleanup()

    def test_hostile_query_does_not_raise(self):
        tmp = tempfile.TemporaryDirectory(); path = os.path.join(tmp.name, "s.db")
        db = sheets.connect(path); orig = sheets.SHEETS_DB; sheets.SHEETS_DB = path
        try:
            for q in ['"', "AND OR", "a* -", "NEAR(", "col:x", "))((", "'; drop table sheet; --"]:
                res, err = sheets.search(q, db=db)
                self.assertTrue(err is None or isinstance(err, str))
        finally:
            sheets.SHEETS_DB = orig; db.close(); tmp.cleanup()

if __name__ == "__main__":
    unittest.main(verbosity=1)
