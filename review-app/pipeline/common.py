"""Shared paths and text extraction. Standard library only."""
import os, re, zipfile, email, email.policy
import xml.etree.ElementTree as ET

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.environ.get("DEALROOM_SOURCE", os.path.join(os.path.dirname(APP), "dealroom_data", "harvey-labs", "tasks"))
DATA = os.path.join(APP, "data")
CACHE = os.path.join(APP, "cache", "pdf")
DB = os.path.join(DATA, "docs.db")
TYPES = ("docx", "xlsx", "pptx", "eml", "txt")

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
S = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"

def find_files():
    """Every reviewable document under <task>/documents/, in a stable order."""
    out = []
    for root, dirs, files in os.walk(SOURCE):
        dirs.sort()
        rel = os.path.relpath(root, SOURCE).split(os.sep)
        if "documents" not in rel:
            continue
        for f in sorted(files):
            ext = f.rsplit(".", 1)[-1].lower()
            if ext in TYPES and not f.startswith(("~$", ".")):
                out.append((os.path.relpath(os.path.join(root, f), SOURCE), ext))
    return out

def natural(name):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", name)]

def docx_lines(z):
    root = ET.fromstring(z.read("word/document.xml"))
    lines = []
    for p in root.iter(W + "p"):
        parts = []
        for e in p.iter():
            if e.tag == W + "t": parts.append(e.text or "")
            elif e.tag in (W + "tab", W + "br"): parts.append(" ")
        line = "".join(parts).strip()
        if line: lines.append(line)
    return lines, {"tables": sum(1 for _ in root.iter(W + "tbl")),
                   "images": sum(1 for n in z.namelist() if n.startswith("word/media/"))}

def pptx_lines(z):
    slides = sorted((n for n in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", n)), key=natural)
    lines = []
    for n in slides:
        for p in ET.fromstring(z.read(n)).iter(A + "p"):
            line = "".join(t.text or "" for t in p.iter(A + "t")).strip()
            if line: lines.append(line)
    return lines, {"slides": len(slides)}

def col_index(ref):
    n = 0
    for c in ref:
        if not c.isalpha(): break
        n = n * 26 + ord(c.upper()) - 64
    return n - 1

def xlsx_sheets(z):
    """[(sheet name, [[cell, ...], ...])] using cached formula values."""
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).iter(S + "si"):
            shared.append("".join(t.text or "" for t in si.iter(S + "t")))
    rels = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
    sheets = []
    for sh in ET.fromstring(z.read("xl/workbook.xml")).iter(S + "sheet"):
        target = rels[sh.get(R + "id")]
        path = target.lstrip("/") if target.startswith("/") else "xl/" + target
        rows = []
        for row in ET.fromstring(z.read(path)).iter(S + "row"):
            cells = []
            for c in row.findall(S + "c"):
                kind, v = c.get("t"), c.findtext(S + "v")
                if kind == "s" and v is not None: val = shared[int(v)]
                elif kind == "inlineStr": val = "".join(t.text or "" for t in c.iter(S + "t"))
                elif v is None:
                    f = c.findtext(S + "f")
                    val = "=" + f if f else ""
                else: val = v
                i = col_index(c.get("r") or "")
                if i < 0: i = len(cells)
                if i > 500: continue
                cells.extend([""] * (i - len(cells)))
                cells.append(val)
            if any(cells): rows.append(cells)
        sheets.append((sh.get("name"), rows))
    return sheets

def read_eml(path):
    with open(path, "rb") as f:
        msg = email.message_from_binary_file(f, policy=email.policy.default)
    body = msg.get_body(preferencelist=("plain", "html"))
    text = ""
    if body is not None:
        text = body.get_content()
        if body.get_content_subtype() == "html":
            text = re.sub(r"<[^>]+>", " ", text)
    attachments = [a.get_filename() or "(unnamed)" for a in msg.iter_attachments()]
    headers = {k: str(msg[k]) for k in ("From", "To", "Cc", "Date", "Subject") if msg[k]}
    return headers, text, attachments

def extract(path, ext):
    """-> (lines of text, type-specific features)"""
    if ext in ("docx", "pptx", "xlsx"):
        with zipfile.ZipFile(path) as z:
            if ext == "docx": return docx_lines(z)
            if ext == "pptx": return pptx_lines(z)
            lines, rows_n, cells_n = [], 0, 0
            sheets = xlsx_sheets(z)
            for name, rows in sheets:
                lines.append("## " + (name or ""))
                for r in rows:
                    lines.append(" | ".join(r).strip())
                    rows_n += 1
                    cells_n += sum(1 for c in r if c != "")
            return lines, {"sheets": len(sheets), "rows": rows_n, "cells": cells_n}
    if ext == "eml":
        h, text, att = read_eml(path)
        lines = ["Subject: " + h.get("Subject", "")] + [l.strip() for l in text.splitlines() if l.strip()]
        return lines, {"attachments": len(att), "sender": h.get("From", "")}
    with open(path, encoding="utf-8", errors="replace") as f:
        return [l.strip() for l in f if l.strip()], {}
