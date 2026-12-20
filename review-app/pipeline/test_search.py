"""Search tests on a throwaway index: ranking, phrases, exclusion, stemming, hostile input, incremental update."""
import os, sqlite3, tempfile, zlib, unittest
import common, search_index as S

DOCS = [
    (1, "a.docx", "d1", "The Reuters wire reported matter HO-14327 on Tuesday."),
    (2, "b.docx", "d1", "Thomson Reuters ONESOURCE tax software licence."),
    (3, "c.docx", "d2", "Payment schedule. Payments are due monthly."),
    (4, "reuters-notes.txt", "d2", "Unrelated body text about trains."),
]

class T(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        S.SEARCH_DB = os.path.join(self.tmp, "search.db"); S.DB = os.path.join(self.tmp, "docs.db")
        db = sqlite3.connect(S.DB)
        db.execute("create table docs(id integer primary key, name, deal, texthash, text blob)")
        for i, n, d, t in DOCS: db.execute("insert into docs values (?,?,?,?,?)", (i, n, d, f"h{i}", zlib.compress(t.encode())))
        db.commit(); db.close()
        S.build()
    def ids(self, q, **k): return [i for i, _ in S.search(q, **k)[0]]
    def test_identifier_is_a_phrase(self): self.assertEqual(self.ids("HO-14327"), [1])
    def test_filename_ranks_first(self): self.assertEqual(self.ids("reuters")[0], 4)   # name weight 10
    def test_phrase_and_exclusion(self):
        self.assertEqual(self.ids('"thomson reuters"'), [2]); self.assertNotIn(2, self.ids("reuters -tax"))
    def test_stemming_and_prefix(self):
        self.assertEqual(self.ids("payment"), [3]); self.assertIn(1, self.ids("report*"))
    def test_any_word(self): self.assertEqual(sorted(self.ids("trains wire", any_word=True)), [1, 4])
    def test_hostile_input_never_errors(self):
        for q in ['"', 'a" OR "', "NEAR(", "* ", ":", "AND", "col:x", "'; drop table fts;--", "(", "-"]:
            try: S.search(q)
            except ValueError: self.fail(q)
    def test_highlight_follows_stem(self):
        rows, hl = S.search("reuters"); self.assertIn("<mark>Reuters</mark>", S.snippet(DOCS[0][3], hl))
        self.assertIn("<mark>Reuter</mark>", S.snippet("Dr. Reuter spoke", hl))
    def test_snippet_escapes_html(self):
        _, hl = S.search("script"); self.assertNotIn("<script", S.snippet("<script>alert(1)</script>", hl))
    def test_incremental_update_and_delete(self):
        db = sqlite3.connect(S.DB)
        db.execute("update docs set text=?, texthash='new' where id=3", (zlib.compress(b"nothing relevant"),))
        db.execute("delete from docs where id=4"); db.commit(); db.close()
        self.assertEqual(S.build(), 1)
        self.assertEqual(self.ids("payment"), []); self.assertNotIn(4, self.ids("trains")); self.assertEqual(S.build(), 0)

if __name__ == "__main__": unittest.main()
