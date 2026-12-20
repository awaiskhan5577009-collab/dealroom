"""Render Word and PowerPoint files to PDF with LibreOffice (resumable); record page counts."""
import os, sys, shutil, sqlite3, subprocess, tempfile, threading
from concurrent.futures import ThreadPoolExecutor
from common import *

SOFFICE = shutil.which("soffice") or "/Applications/LibreOffice.app/Contents/MacOS/soffice"
BATCH = 25
_local = threading.local()

def pdf_path(doc_id):
    return os.path.join(CACHE, f"{doc_id}.pdf")

def convert(batch):
    """batch: [(id, path, ext)]. One LibreOffice profile per worker thread."""
    if not hasattr(_local, "profile"):
        _local.profile = tempfile.mkdtemp(prefix="lo-profile-")
    with tempfile.TemporaryDirectory() as tmp:
        inputs = []
        for doc_id, rel, ext in batch:
            link = os.path.join(tmp, f"{doc_id}.{ext}")
            shutil.copyfile(os.path.join(SOURCE, rel), link)
            inputs.append(link)
        out = os.path.join(tmp, "out")
        try:
            subprocess.run([SOFFICE, "-env:UserInstallation=file://" + _local.profile, "--headless",
                            "--convert-to", "pdf", "--outdir", out, *inputs],
                           capture_output=True, timeout=60 + 20 * len(batch))
        except subprocess.TimeoutExpired:
            print("  timeout on a batch", flush=True)
        for doc_id, _, _ in batch:
            made = os.path.join(out, f"{doc_id}.pdf")
            if os.path.exists(made):
                shutil.move(made, pdf_path(doc_id))

if __name__ == "__main__":
    os.makedirs(CACHE, exist_ok=True)
    db = sqlite3.connect(DB)
    rows = db.execute("select id, path, type from docs where type in ('docx','pptx') order by id").fetchall()
    todo = [r for r in rows if not os.path.exists(pdf_path(r[0]))]
    print(f"rendering {len(todo)} of {len(rows)}", flush=True)
    batches = [todo[i:i + BATCH] for i in range(0, len(todo), BATCH)]
    with ThreadPoolExecutor(max_workers=os.cpu_count() or 4) as ex:
        for n, _ in enumerate(ex.map(convert, batches), 1):
            if n % 40 == 0: print(f"  {n * BATCH}/{len(todo)}", flush=True)
    print("missing after render:", sum(not os.path.exists(pdf_path(r[0])) for r in rows))
