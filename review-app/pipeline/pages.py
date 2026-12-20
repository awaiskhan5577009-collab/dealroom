"""Count pages in the rendered PDFs -> table pages(doc, n). Safe to re-run."""
import os, sqlite3
import pymupdf as fitz
from common import DB, CACHE

def count(doc_id):
    try:
        with fitz.open(os.path.join(CACHE, f"{doc_id}.pdf")) as pdf:
            return pdf.page_count
    except Exception:
        return None

if __name__ == "__main__":
    db = sqlite3.connect(DB)
    db.execute("create table if not exists pages(doc integer primary key, n integer)")
    ids = [r[0] for r in db.execute("select id from docs where type in ('docx','pptx')")]
    found = [(i, n) for i in ids if (n := count(i)) is not None]
    db.executemany("insert or replace into pages values(?,?)", found)
    db.commit()
    print(f"page counts for {len(found)} of {len(ids)} Word/PowerPoint files")
