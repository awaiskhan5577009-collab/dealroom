"""Tests for the checks on a model's answer. Nothing is sent. Run: python3 pipeline/test_llm_send.py"""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import llm_send as s

class Checks(unittest.TestCase):
    def test_amounts_match_by_value(self):
        src = "Labor cost $(48,200,000); total $175,600,000; rate 4.5% and shares 1,386,412."
        self.assertEqual(s.missing_figures("$48.2M labor, $175.6 million total, 4.5%", src), [])
        self.assertEqual(s.missing_figures("a $85 million pool at 9%", src), ["$85 million", "9%"])
    def test_an_id_or_quote_from_another_cluster_is_flagged(self):
        batch = {"clusters": [{"key": "C1"}]}
        entry = {"key": "C1", "summary": "Pays $10 [7][99].", "key_figures": [{"quote": "pays ten", "doc_id": 7}]}
        out = s.check(batch, [entry], {"C1": {7: "The buyer pays $10."}})["C1"]
        self.assertEqual((out["ids_from_elsewhere"], out["quotes_not_found"], out["numbers_not_in_text"]), ([99], 1, []))
    def test_a_missing_cluster(self):
        self.assertTrue(s.check({"clusters": [{"key": "C2"}]}, [], {"C2": {}})["C2"]["missing"])

if __name__ == "__main__":
    unittest.main()
