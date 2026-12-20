"""One command: scan what changed -> cluster -> render -> page counts -> scan.md. Saved results are reused."""
import os, sqlite3, subprocess, sys
from common import DB, DATA
import cluster, extract

def step(script, *args):
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), script), *args], check=True)

if __name__ == "__main__":
    changed = extract.main("--rescan" in sys.argv)
    db = sqlite3.connect(DB)
    # recluster unless every document is already placed at every level (also repairs an interrupted run)
    complete = (db.execute("select 1 from sqlite_master where name='members'").fetchone() and
                db.execute("select count(*) from members").fetchone()[0] == len(cluster.LEVELS) * db.execute("select count(*) from docs").fetchone()[0])
    db.close()
    if changed or not complete:
        step("cluster.py")
    step("render.py")   # skips files already rendered
    step("pages.py")
    step("report.py")
    step("search_index.py")   # BM25 index; indexes only new or changed documents
    step("sheets.py")         # spreadsheet index: sheets, rows, formulas, links between sheets; only new or changed workbooks
    if os.path.isdir(os.path.join(DATA, "kg")): step("consent_loop.py", "--all")   # needs the knowledge graphs (pipeline/kg.py --all)
    step("risks.py")
