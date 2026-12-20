"""Tests for the email chunking. Run with the python that has the vector packages or any python: python3 pipeline/test_email_index.py"""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import email_index as e, vector_index as v

HEAD = {"Subject": "Notice", "Date": "Tue, 05 Mar 2024 10:00:00 +0000", "From": "a@x.example", "To": "b@y.example", "Cc": "", "Attachments": ""}

class Chunks(unittest.TestCase):
    def test_every_chunk_carries_the_header_and_nothing_is_lost(self):
        body = "\n\n".join(f"Paragraph {i}. " + "word " * 80 for i in range(12))
        parts = e.chunks_of(HEAD, body)
        self.assertGreater(len(parts), 1)
        self.assertTrue(all(p.startswith("Subject: Notice\nDated March 5, 2024") and len(p) <= e.MAX_CHARS + 10 for p in parts))
        self.assertTrue(all(any(f"Paragraph {i}." in p for p in parts) for i in range(12)))
    def test_one_very_long_paragraph_is_cut(self):
        self.assertTrue(all(len(c) <= 500 for c in e.split("x" * 1800, 500))); self.assertEqual("".join(e.split("x" * 1800, 500)).count("x"), 1800)
    def test_the_date_is_read_back(self):
        self.assertEqual(v.doc_date("notice.eml", e.header_lines(HEAD)), "2024-03-05")
    def test_empty_body(self):
        self.assertEqual(len(e.chunks_of(HEAD, "")), 1)

if __name__ == "__main__":
    unittest.main()
