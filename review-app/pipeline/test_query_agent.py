"""Tests for the query engine on a made-up data room. No real search and nothing sent. Run: python3 pipeline/test_query_agent.py"""
import json, os, sys, tempfile, threading, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import query_agent as qa

class Room:
    docs = {1: {"id": 1, "name": "widget-supply-agreement.docx", "path": "x/documents/a/widget-supply-agreement.docx", "folder": "a"}}
    body = "The widget supplier may terminate this agreement on a change of control. The termination fee is $5,000,000 payable within thirty days."
    def search(self, q, limit=8): return [{"doc_id": 1, "name": self.docs[1]["name"], "folder": "a", "score": 1.0, "snippet": self.body[:80]}]
    def text(self, i): return self.body

def script(*replies):
    seen = []
    def ask(messages, run, stop):
        seen.append(messages[1]["content"]); return json.dumps(replies[min(len(seen), len(replies)) - 1])
    return ask, seen

class Engine(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.old, qa.ROOT = qa.ROOT, self.tmp.name
    def tearDown(self): qa.ROOT = self.old; self.tmp.cleanup()
    def run_one(self, *replies, title="Widget supplier termination on change of control"):
        ask, seen = script(*replies)
        r = qa.Run("d", {"id": "C-1", "title": title}, "glm")
        qa.run_model(r, Room(), threading.Event(), ask)
        return qa.trace("d", "C-1"), seen
    def test_search_read_answer(self):
        t, seen = self.run_one({"action": "search", "query": "widget termination"}, {"action": "read", "doc_id": 1},
                               {"action": "answer", "summary_of_last_read": "Supplier may terminate on change of control.", "answer": "Yes, a $5,000,000 fee.", "sufficient": "yes",
                                "evidence": [{"doc_id": 1, "quote": "The termination fee is $5,000,000"}]})
        self.assertEqual((t["status"], t["sufficient"], [h["action"] for h in t["hops"]]), ("answered", "yes", ["search", "read", "answer"]))
        self.assertTrue(t["evidence"][0]["found_in_text_read"])
        s = qa.read_summary("d", "summary_widget-supply-agreement.json")
        self.assertEqual(s["summary"], "Supplier may terminate on change of control."); self.assertFalse(s["reads"][0]["reread"])
    def test_ten_hops_then_unanswerable(self):
        t, seen = self.run_one({"action": "search", "query": "x"})
        self.assertEqual((t["status"], t["sufficient"], len(t["hops"]), len(seen)), ("unanswerable", "no", 10, 10))
        self.assertIn("last step", seen[-1])
    def test_reading_again_keeps_the_part_reread(self):
        self.run_one({"action": "read", "doc_id": 1}, {"action": "read", "doc_id": 1, "summary_of_last_read": "First reading."}, {"action": "unanswerable", "summary_of_last_read": "Second reading."})
        s = qa.read_summary("d", "summary_widget-supply-agreement.json")
        self.assertEqual([r["reread"] for r in s["reads"]], [False, True])
        self.assertIn("part_reread", s["reads"][1]); self.assertIn("[re-read", s["summary"]); self.assertIn("Second reading.", s["summary"])
    def test_an_answer_with_an_invented_quote_is_not_accepted_as_answered(self):
        t, _ = self.run_one({"action": "read", "doc_id": 1}, {"action": "answer", "answer": "No.", "sufficient": "yes", "evidence": [{"doc_id": 1, "quote": "there is no fee"}]})
        self.assertEqual((t["status"], t["sufficient"]), ("unverified", "partial"))
    def test_extractive_never_claims_an_answer(self):
        r = qa.Run("d", {"id": "C-2", "title": "widget supplier termination change of control"}, "extractive")
        qa.run_extractive(r, Room(), threading.Event())
        self.assertIn(r.t["status"], ("evidence only", "unanswerable")); self.assertLessEqual(len(r.t["hops"]), 10)
        r = qa.Run("d", {"id": "C-3", "title": "pension underfunding actuarial valuation shortfall"}, "extractive")
        qa.run_extractive(r, Room(), threading.Event())
        self.assertEqual((r.t["status"], r.t["sufficient"]), ("unanswerable", "no"))
    def test_two_files_of_one_name_get_two_summaries(self):
        a, _ = qa.save_read("d", {"id": 1, "name": "n.docx", "path": "a"}, "q", 1, 0, 9, "x", "one", "t")
        b, _ = qa.save_read("d", {"id": 2, "name": "n.docx", "path": "b"}, "q", 2, 0, 9, "x", "two", "t")
        self.assertEqual((a, b), ("summary_n.json", "summary_n_2.json"))
    def test_paths_are_checked(self):
        for bad in (lambda: qa.read_summary("d", "summary_../x.json"), lambda: qa.trace_path("d", "../x"), lambda: qa.task_path("../x")):
            with self.assertRaises(KeyError): bad()

class Task(unittest.TestCase):
    def test_the_grading_text_is_never_loaded_with_the_queries(self):
        t = qa.load_task("aerospace-vertical-integration")
        self.assertTrue(t["queries"]); self.assertEqual({k for q in t["queries"] for k in q}, {"id", "title"})

if __name__ == "__main__":
    unittest.main()
