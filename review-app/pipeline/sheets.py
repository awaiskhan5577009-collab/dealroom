#!/usr/bin/env python3
"""Spreadsheet index: sheets, headers, rows, the formulas written in cells, and the links between sheets. No model calls.

  python3 pipeline/sheets.py                 # index new or changed workbooks into data/sheets.db
  python3 pipeline/sheets.py --rebuild       # start over
  python3 pipeline/sheets.py --q 'dissenting shares'

What it keeps, per workbook:
  * one BM25 entry per sheet (name x10, column headers x5, every row as "header: value" pairs), so a hit is a sheet
    and its matching rows, not a whole workbook;
  * every formula. Almost none of the workbooks contain real formulas: the formulas are TEXT in cells
    (e.g. "=SUMIFS(Schedule_1.1_Sites!N:N,...)"), either as the cell's own content or in a "Formula / Source" column
    next to the number they describe. Both kinds are read;
  * links between sheets: a sheet whose formulas mention another sheet or table, or whose "Related Tab" column names one;
  * a check of each formula it can evaluate: the formula is computed from the stored values, and where a number sits
    beside the formula text, the two are compared. A difference is a lead, not an error in the workbook.
"""
import argparse, collections, math, os, re, sqlite3, sys, time, zipfile, zlib
import xml.etree.ElementTree as ET
from common import DATA, DB, SOURCE
import search_index

SHEETS_DB = os.path.join(DATA, "sheets.db")
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
RNS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
BODY_CAP = 150_000
WEIGHTS = (10.0, 5.0, 1.0)   # sheet name, headers, rows

# ---------- reading a workbook ----------
def col_num(letters):
    n = 0
    for ch in letters: n = n * 26 + ord(ch) - 64
    return n

def col_name(n):
    s = ""
    while n: n, r = divmod(n - 1, 26); s = chr(65 + r) + s
    return s

CELL = re.compile(r"\$?([A-Z]{1,3})\$?(\d+)$")

class Sheet:
    def __init__(self, name):
        self.name, self.cells, self.real, self.maxr, self.maxc = name, {}, {}, 0, 0
    def get(self, r, c): return self.cells.get((r, c))

class Workbook:
    def __init__(self):
        self.sheets, self.tables = [], {}     # tables: name -> (sheet, r1, c1, r2, c2, [column names])
    def sheet(self, name):
        low = name.lower()
        return next((s for s in self.sheets if s.name.lower() == low), None)

def number(v):
    f = float(v)
    return int(f) if f.is_integer() and abs(f) < 1e15 else f

def parse_workbook(src):
    z = zipfile.ZipFile(src)
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).iter(NS + "si"):
            shared.append("".join(t.text or "" for t in si.iter(NS + "t")))
    rels = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
    wb = Workbook()
    for sh in ET.fromstring(z.read("xl/workbook.xml")).iter(NS + "sheet"):
        target = rels[sh.get(RNS + "id")]
        path = target.lstrip("/") if target.startswith("/") else "xl/" + target
        sheet = Sheet(sh.get("name"))
        for c in ET.fromstring(z.read(path)).iter(NS + "c"):
            m = CELL.match(c.get("r") or "")
            if not m: continue
            col, row = col_num(m[1]), int(m[2])
            t, v, f = c.get("t"), c.findtext(NS + "v"), c.find(NS + "f")
            if t == "s" and v is not None: val = shared[int(v)]
            elif t == "inlineStr": val = "".join(x.text or "" for x in c.iter(NS + "t"))
            elif t == "b": val = v == "1"
            elif t in ("str", "e"): val = v or ""
            elif v is None: val = None
            else:
                try: val = number(v)
                except ValueError: val = v
            if f is not None and f.text: sheet.real[(row, col)] = "=" + f.text
            if val is None or val == "": continue
            sheet.cells[(row, col)] = val
            sheet.maxr, sheet.maxc = max(sheet.maxr, row), max(sheet.maxc, col)
        # tables of this sheet (structured references like Orders[Amount])
        relpath = os.path.dirname(path) + "/_rels/" + os.path.basename(path) + ".rels"
        if relpath in z.namelist():
            for rel in ET.fromstring(z.read(relpath)):
                tgt = rel.get("Target", "")
                if "tables/" in tgt:
                    tp = "xl/" + tgt.split("../")[-1] if not tgt.startswith("/") else tgt.lstrip("/")
                    try: t = ET.fromstring(z.read(tp))
                    except KeyError: continue
                    a = re.match(r"([A-Z]+)(\d+):([A-Z]+)(\d+)", t.get("ref", ""))
                    if a: wb.tables[t.get("displayName") or t.get("name")] = (sheet, int(a[2]), col_num(a[1]), int(a[4]), col_num(a[3]), [c.get("name") for c in t.iter(NS + "tableColumn")])
        wb.sheets.append(sheet)
    return wb

TYPE_HINT = re.compile(r"\s*\((?:text|number|date|date/text|boolean|currency|percent|integer|ID|id)[^)]*\)\s*$", re.I)

def header_row(sheet):
    """The first of the top ten rows that is mostly text across at least two cells."""
    for r in range(1, min(sheet.maxr, 10) + 1):
        vals = [sheet.get(r, c) for c in range(1, sheet.maxc + 1) if sheet.get(r, c) is not None]
        text = [v for v in vals if isinstance(v, str) and v.strip()]
        if len(text) >= 2 and len(text) >= 0.6 * len(vals): return r
    return 1

def headers_of(sheet, hr):
    return {c: TYPE_HINT.sub("", str(sheet.get(hr, c))).strip() for c in range(1, sheet.maxc + 1) if sheet.get(hr, c) is not None}

def show(v):
    if isinstance(v, bool): return "TRUE" if v else "FALSE"
    if isinstance(v, float) and v.is_integer() and abs(v) < 1e15: v = int(v)
    if isinstance(v, float): return f"{v:.6g}" if abs(v) < 1e6 else f"{v:.2f}"
    if isinstance(v, int) and abs(v) >= 10000: return f"{v} ({v:,})"
    return str(v)

# ---------- evaluating formula text ----------
class Unsupported(Exception): pass
class CalcError(Exception): pass

class Range:
    def __init__(self, sheet, r1, c1, r2, c2):
        self.sheet, self.r1, self.c1 = sheet, r1, c1
        self.r2, self.c2 = min(r2, max(sheet.maxr, r1)), min(c2, max(sheet.maxc, c1))
    def values(self):
        for r in range(self.r1, self.r2 + 1):
            for c in range(self.c1, self.c2 + 1): yield self.sheet.get(r, c)
    def shape(self): return (self.r2 - self.r1 + 1, self.c2 - self.c1 + 1)
    def at(self, i): n = self.c2 - self.c1 + 1; return self.sheet.get(self.r1 + i // n, self.c1 + i % n)

TOKEN = re.compile(r"""\s*(?:
  (?P<str>"(?:[^"]|"")*")
 |(?P<num>\d+(?:\.\d+)?(?:[eE][+-]?\d+)?%?)
 |(?P<ref>(?:(?:'(?:[^']|'')+'|[A-Za-z_][\w.]*)!)?(?:\$?[A-Z]{1,3}\$?\d+(?::\$?[A-Z]{1,3}\$?\d+)?|\$?[A-Z]{1,3}:\$?[A-Z]{1,3})(?![\w(\[]))
 |(?P<tbl>[A-Za-z_]\w*\[(?:[^\[\]]|\[[^\]]*\])*\])
 |(?P<name>[A-Za-z_][\w.]*)
 |(?P<op><=|>=|<>|[-+*/^&=<>(),%])
)""", re.X)

def tokenize(text):
    pos, out = 0, []
    while pos < len(text):
        m = TOKEN.match(text, pos)
        if not m or m.end() == pos:
            if text[pos:].strip() == "": break
            raise Unsupported(f"cannot read {text[pos:pos + 12]!r}")
        pos = m.end(); kind = m.lastgroup
        out.append((kind, m.group(kind)))
    return out

class Parser:
    """Formula text -> tree. Comparison < & < + - < * / < ^ < unary minus."""
    def __init__(self, tokens): self.t, self.i = tokens, 0
    def peek(self): return self.t[self.i] if self.i < len(self.t) else (None, None)
    def take(self): tok = self.peek(); self.i += 1; return tok
    def expect(self, op):
        if self.take()[1] != op: raise Unsupported(f"expected {op}")
    def parse(self):
        node = self.compare()
        if self.i != len(self.t): raise Unsupported("unexpected text after the formula")
        return node
    def compare(self):
        a = self.concat()
        while self.peek()[0] == "op" and self.peek()[1] in ("=", "<>", "<", ">", "<=", ">="):
            op = self.take()[1]; a = ("bin", op, a, self.concat())
        return a
    def concat(self):
        a = self.add()
        while self.peek() == ("op", "&"): self.take(); a = ("bin", "&", a, self.add())
        return a
    def add(self):
        a = self.mul()
        while self.peek()[0] == "op" and self.peek()[1] in "+-" and self.peek()[1]:
            op = self.take()[1]; a = ("bin", op, a, self.mul())
        return a
    def mul(self):
        a = self.power()
        while self.peek()[0] == "op" and self.peek()[1] in ("*", "/"):
            op = self.take()[1]; a = ("bin", op, a, self.power())
        return a
    def power(self):
        a = self.unary()
        while self.peek() == ("op", "^"): self.take(); a = ("bin", "^", a, self.unary())
        return a
    def unary(self):
        if self.peek() == ("op", "-"): self.take(); return ("neg", self.unary())
        if self.peek() == ("op", "+"): self.take(); return self.unary()
        return self.atom()
    def atom(self):
        kind, val = self.take()
        if kind == "num":
            node = ("num", float(val.rstrip("%")) / (100 if val.endswith("%") else 1))
        elif kind == "str": node = ("str", val[1:-1].replace('""', '"'))
        elif kind == "ref": node = ("ref", val)
        elif kind == "tbl": node = ("tbl", val)
        elif kind == "name":
            if self.peek() == ("op", "("):
                self.take(); args = []
                if self.peek() != ("op", ")"):
                    while True:
                        args.append(self.compare() if self.peek() not in (("op", ","), ("op", ")")) else ("blank",))
                        if self.peek() == ("op", ","): self.take(); continue
                        break
                self.expect(")"); node = ("call", val.upper(), args)
            elif val.upper() in ("TRUE", "FALSE"): node = ("bool", val.upper() == "TRUE")
            else: raise Unsupported(f"name {val}")
        elif (kind, val) == ("op", "("):
            node = self.compare(); self.expect(")")
        else: raise Unsupported(f"unexpected {val}")
        if self.peek() == ("op", "%"): self.take(); node = ("bin", "/", node, ("num", 100.0))
        return node

def to_num(v):
    if v is None or v == "": return 0.0
    if isinstance(v, bool): return 1.0 if v else 0.0
    if isinstance(v, (int, float)): return float(v)
    try: return float(str(v).replace(",", "").replace("$", ""))
    except ValueError: raise CalcError("#VALUE!")

def criterion(crit):
    """COUNTIF-style criterion -> predicate."""
    if isinstance(crit, bool): return lambda v: isinstance(v, bool) and v == crit
    if isinstance(crit, (int, float)): return lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and float(v) == float(crit)
    s = str(crit)
    m = re.match(r"(<=|>=|<>|<|>|=)(.*)$", s)
    op, rest = (m[1], m[2]) if m else ("=", s)
    try: num = float(rest)
    except ValueError: num = None
    if num is not None and op != "=" or (num is not None and op == "="):
        def pred(v, op=op, num=num):
            if isinstance(v, bool) or not isinstance(v, (int, float)): return op == "<>"
            return {"=": v == num, "<>": v != num, "<": v < num, ">": v > num, "<=": v <= num, ">=": v >= num}[op]
        return pred
    if rest.upper() in ("TRUE", "FALSE"):
        want = rest.upper() == "TRUE"
        return (lambda v: isinstance(v, bool) and v == want) if op == "=" else (lambda v: not (isinstance(v, bool) and v == want))
    rx = re.compile("^" + re.escape(rest).replace(r"\*", ".*").replace(r"\?", ".") + "$", re.I | re.S)
    if op == "=": return lambda v: v is not None and not isinstance(v, bool) and bool(rx.match(str(v)))
    if op == "<>": return lambda v: not (v is not None and bool(rx.match(str(v))))
    raise Unsupported("text comparison in a criterion")

class Evaluator:
    def __init__(self, wb, sheet): self.wb, self.sheet = wb, sheet

    def run(self, text):
        return self.ev(Parser(tokenize(text.lstrip("="))).parse())

    def resolve(self, ref):
        sheet, body = self.sheet, ref
        if "!" in ref:
            name, body = ref.rsplit("!", 1)
            name = name[1:-1].replace("''", "'") if name.startswith("'") else name
            sheet = self.wb.sheet(name)
            if sheet is None: raise Unsupported(f"no sheet {name}")
        parts = body.replace("$", "").split(":")
        if len(parts) == 1:
            m = CELL.match(parts[0]); return sheet, col_num(m[1]), int(m[2]), col_num(m[1]), int(m[2]), True
        if parts[0].isalpha():       # whole columns
            return sheet, col_num(parts[0]), 1, col_num(parts[1]), 1048576, False
        a, b = CELL.match(parts[0]), CELL.match(parts[1])
        return sheet, col_num(a[1]), int(a[2]), col_num(b[1]), int(b[2]), False

    def ev(self, n):
        k = n[0]
        if k in ("num", "str", "bool"): return n[1]
        if k == "blank": return None
        if k == "neg": return -to_num(self.ev(n[1]))
        if k == "ref":
            sheet, c1, r1, c2, r2, single = self.resolve(n[1])
            if single: return sheet.get(r1, c1)
            if r2 == 1048576: r1, r2 = 1, sheet.maxr
            return Range(sheet, r1, c1, r2, c2)
        if k == "tbl":
            m = re.match(r"([A-Za-z_]\w*)\[(?:\[?([^\]\[]+)\]?)\]$", n[1])
            if not m or m[1] not in self.wb.tables: raise Unsupported(f"table {n[1]}")
            sheet, r1, c1, r2, c2, cols = self.wb.tables[m[1]]
            if m[2] not in cols: raise Unsupported(f"column {m[2]}")
            c = c1 + cols.index(m[2]); return Range(sheet, r1 + 1, c, r2, c)
        if k == "bin":
            op = n[1]; a, b = self.ev(n[2]), self.ev(n[3])
            if op == "&": return ("" if a is None else show(a)) + ("" if b is None else show(b))
            if op in ("=", "<>", "<", ">", "<=", ">="):
                if isinstance(a, str) and isinstance(b, str): a, b = a.lower(), b.lower()
                elif isinstance(a, str) != isinstance(b, str) and a is not None and b is not None: return op == "<>"
                else: a, b = (0 if a is None else a), (0 if b is None else b)
                return {"=": a == b, "<>": a != b, "<": a < b, ">": a > b, "<=": a <= b, ">=": a >= b}[op]
            x, y = to_num(a), to_num(b)
            if op == "+": return x + y
            if op == "-": return x - y
            if op == "*": return x * y
            if op == "/":
                if y == 0: raise CalcError("#DIV/0!")
                return x / y
            return x ** y
        return self.call(n[1], n[2])

    def nums(self, args):
        out = []
        for a in args:
            v = self.ev(a)
            if isinstance(v, Range): out += [float(x) for x in v.values() if isinstance(x, (int, float)) and not isinstance(x, bool)]
            elif v is not None: out.append(to_num(v))
        return out

    def call(self, f, args):
        if f == "SUM": return sum(self.nums(args))
        if f == "AVERAGE":
            x = self.nums(args)
            if not x: raise CalcError("#DIV/0!")
            return sum(x) / len(x)
        if f in ("MIN", "MAX"):
            x = self.nums(args); return (min if f == "MIN" else max)(x) if x else 0.0
        if f == "COUNT": return float(len(self.nums(args)))
        if f == "COUNTA":
            total = 0
            for a in args:
                v = self.ev(a); total += sum(x is not None for x in v.values()) if isinstance(v, Range) else (v is not None)
            return float(total)
        if f == "ABS": return abs(to_num(self.ev(args[0])))
        if f == "ROUND":
            x, d = to_num(self.ev(args[0])), int(to_num(self.ev(args[1])) if len(args) > 1 else 0)
            return math.floor(abs(x) * 10 ** d + 0.5) / 10 ** d * (1 if x >= 0 else -1)
        if f == "IF":
            cond = self.ev(args[0])
            if isinstance(cond, str): raise CalcError("#VALUE!")
            if cond: return self.ev(args[1]) if len(args) > 1 else True
            return self.ev(args[2]) if len(args) > 2 else False
        if f == "IFERROR":
            try: return self.ev(args[0])
            except CalcError: return self.ev(args[1])
        if f == "AND": return all(bool(self.ev(a)) for a in args)
        if f == "OR": return any(bool(self.ev(a)) for a in args)
        if f == "NOT": return not bool(self.ev(args[0]))
        if f in ("COUNTIF", "COUNTIFS", "SUMIF", "SUMIFS"):
            sumrange, pairs = None, []
            if f == "SUMIFS": sumrange, rest = self.ev(args[0]), args[1:]
            elif f == "SUMIF":
                rest = args[:2]; sumrange = self.ev(args[2]) if len(args) > 2 else None
            else: rest = args
            for i in range(0, len(rest), 2): pairs.append((self.ev(rest[i]), criterion(self.ev(rest[i + 1]))))
            if not all(isinstance(r, Range) for r, _ in pairs): raise Unsupported("criteria range")
            if f == "SUMIF" and sumrange is None: sumrange = pairs[0][0]
            if sumrange is not None and not isinstance(sumrange, Range): raise Unsupported("sum range")
            n = pairs[0][0].shape()[0] * pairs[0][0].shape()[1]
            total, count = 0.0, 0
            for i in range(n):
                if all(p(r.at(i)) for r, p in pairs):
                    count += 1
                    if sumrange is not None:
                        v = sumrange.at(i) if i < sumrange.shape()[0] * sumrange.shape()[1] else None
                        if isinstance(v, (int, float)) and not isinstance(v, bool): total += v
            return float(count) if f.startswith("COUNT") else total
        if f == "XLOOKUP":
            key, look, ret = self.ev(args[0]), self.ev(args[1]), self.ev(args[2])
            if not (isinstance(look, Range) and isinstance(ret, Range)): raise Unsupported("lookup range")
            for i in range(look.shape()[0] * look.shape()[1]):
                v = look.at(i)
                if v is not None and key is not None and (v == key or str(v).lower() == str(key).lower()): return ret.at(i)
            if len(args) > 3: return self.ev(args[3])
            raise CalcError("#N/A")
        if f == "INDEX":
            rng = self.ev(args[0])
            if not isinstance(rng, Range): raise Unsupported("index range")
            r = int(to_num(self.ev(args[1]))); c = int(to_num(self.ev(args[2]))) if len(args) > 2 else 1
            if rng.shape()[1] == 1 or len(args) == 2: return rng.sheet.get(rng.r1 + r - 1, rng.c1) if rng.shape()[1] == 1 else rng.sheet.get(rng.r1, rng.c1 + r - 1)
            return rng.sheet.get(rng.r1 + r - 1, rng.c1 + c - 1)
        raise Unsupported(f"function {f}")

def evaluate(wb, sheet, text):
    return Evaluator(wb, sheet).run(text)

# ---------- checking the formulas of a sheet ----------
FORMULA_HEADER = re.compile(r"(?i)formula|source|calc|derivation|computation|basis")
STATED = re.compile(r"(?i)^(?:formula|source)\b")   # headers like "Formula / Source": the cell describes the number beside it

def close(a, b):
    return abs(a - b) <= max(0.5, 0.001 * max(abs(a), abs(b)))

PROSE = re.compile(r"[A-Za-z]{3,}\s+[A-Za-z]{2,}\s+[A-Za-z]{2,}")   # three words in a row: a description, not a formula

def check_formula(wb, sheet, r, c, text, hdrs):
    """(status, result, against). A formula is compared with a number only where its column is headed "Formula",
    "Source" or similar: ok when a number in the same row agrees, differs when the header starts with Formula/Source and
    the cell to its left holds a different number (an error in the workbook, or a sheet that holds only a sample of the rows
    the formula covers). computed means nothing stated beside it to compare. Other statuses: text (a description written after an equals sign), unsupported (a function or reference this reader does not handle), error (#DIV/0!, ...)."""
    if PROSE.search(re.sub(r"\"[^\"]*\"|'[^']*'", "", text)): return "text", "", ""      # "=Bridge calculated output less control total"
    try:
        res = evaluate(wb, sheet, text)
    except Unsupported as e: return "unsupported", str(e), ""
    except CalcError as e: return "error", str(e), ""
    except Exception as e: return "unsupported", type(e).__name__, ""   # anything this small reader cannot compute
    if isinstance(res, Range): return "unsupported", "returns a range", ""
    shown = show(res) if not isinstance(res, str) else res[:80]
    if not isinstance(res, (int, float)) or isinstance(res, bool): return "computed", shown, ""
    sib = [v for cc in range(1, sheet.maxc + 1) if cc != c for v in [sheet.get(r, cc)] if isinstance(v, (int, float)) and not isinstance(v, bool)]
    hit = next((v for v in sib if close(float(res), float(v))), None)
    if hit is not None and FORMULA_HEADER.search(hdrs.get(c, "")): return "ok", shown, show(hit)    # a number in the row agrees
    left = sheet.get(r, c - 1) if c > 1 else None
    if STATED.search(hdrs.get(c, "")) and isinstance(left, (int, float)) and not isinstance(left, bool):
        return "differs", shown, show(left)     # a "Formula / Source" cell beside a number it does not reproduce
    return "computed", shown, ""

SHEET_REF = re.compile(r"'((?:[^']|'')+)'!|(?<![\w.'])([A-Za-z_][\w.]*)!")
TABLE_REF = re.compile(r"([A-Za-z_]\w*)\[")
RELATED_HEADER = re.compile(r"(?i)related tab|source tab|source sheet|sheet|tab")

def analyse(wb):
    """Per sheet: header row, headers, body text lines, formulas with their checks; plus the links between sheets."""
    out, edges = [], collections.Counter()
    for si, sh in enumerate(wb.sheets):
        hr = header_row(sh); hdrs = headers_of(sh, hr)
        lines, formulas = [], []
        rows = sorted({r for (r, _) in sh.cells})
        for r in rows:
            if r == hr: continue
            parts = []
            for c in range(1, sh.maxc + 1):
                v = sh.get(r, c)
                if v is None: continue
                if isinstance(v, str) and v.startswith("=") and len(v) > 1: formulas.append((r, c, v)); continue
                h = hdrs.get(c)
                parts.append((f"{h}: " if h else "") + show(v))
            if parts: lines.append(f"{r}\t" + " | ".join(parts))
        for (r, c), text in sh.real.items():
            if not (isinstance(sh.get(r, c), str) and sh.get(r, c).startswith("=")): formulas.append((r, c, text))
        checked = []
        for r, c, text in formulas:
            status, result, against = check_formula(wb, sh, r, c, text, hdrs)
            checked.append(dict(cell=f"{col_name(c)}{r}", row=r, col=c, text=text[:400], status=status, result=result, against=against))
            for m in SHEET_REF.finditer(text):
                dst = wb.sheet((m[1] or m[2]).replace("''", "'"))
                if dst is not None and dst is not sh: edges[(si, wb.sheets.index(dst), "formula")] += 1
            for m in TABLE_REF.finditer(text):
                if m[1] in wb.tables and wb.tables[m[1]][0] is not sh: edges[(si, wb.sheets.index(wb.tables[m[1]][0]), "formula")] += 1
        for c, h in hdrs.items():
            if RELATED_HEADER.search(h) and c > 0:
                for r in rows:
                    v = sh.get(r, c)
                    dst = wb.sheet(v) if isinstance(v, str) else None
                    if dst is not None and dst is not sh: edges[(si, wb.sheets.index(dst), "named")] += 1
        out.append(dict(idx=si, name=sh.name, rows=len(rows), cols=sh.maxc, header_row=hr, headers=list(hdrs.values()), lines=lines, formulas=checked))
    return out, edges

# ---------- the index ----------
def connect(path=None):
    db = sqlite3.connect(path or SHEETS_DB, timeout=60)
    db.executescript("""
      create table if not exists built(doc integer primary key, bytes integer, sheets integer, error text);
      create table if not exists sheet(id integer primary key autoincrement, doc integer, idx integer, name text, deal text, rows integer, cols integer,
        header_row integer, headers text, formulas integer, ok integer, differs integer, computed integer, unsupported integer, error integer, body blob);
      create index if not exists sheet_doc on sheet(doc);
      create table if not exists formula(doc integer, idx integer, cell text, row integer, col integer, text text, status text, result text, against text);
      create index if not exists formula_doc on formula(doc, idx);
      create table if not exists edge(doc integer, src integer, dst integer, kind text, n integer);
      create index if not exists edge_doc on edge(doc);
      create virtual table if not exists sheetfts using fts5(name, headers, body, content='', contentless_delete=1, tokenize='porter unicode61 remove_diacritics 2');
    """)
    return db

def forget(db, doc):
    for (i,) in db.execute("select id from sheet where doc=?", (doc,)).fetchall(): db.execute("delete from sheetfts where rowid=?", (i,))
    for t in ("sheet", "formula", "edge", "built"): db.execute(f"delete from {t} where doc=?", (doc,))

def index_workbook(db, doc, deal, size, wb):
    sheets, edges = analyse(wb)
    forget(db, doc)
    for s in sheets:
        body = "\n".join(s["lines"])[:BODY_CAP]
        cnt = collections.Counter(f["status"] for f in s["formulas"])
        cur = db.execute("insert into sheet(doc, idx, name, deal, rows, cols, header_row, headers, formulas, ok, differs, computed, unsupported, error, body) values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                         (doc, s["idx"], s["name"], deal, s["rows"], s["cols"], s["header_row"], " | ".join(s["headers"]), len(s["formulas"]), cnt["ok"], cnt["differs"], cnt["computed"], cnt["unsupported"], cnt["error"], zlib.compress(body.encode())))
        db.execute("insert into sheetfts(rowid, name, headers, body) values (?,?,?,?)", (cur.lastrowid, re.sub(r"[-_.]+", " ", s["name"]), " ".join(s["headers"]), re.sub(r"^\d+\t", "", body, flags=re.M)))
        db.executemany("insert into formula values (?,?,?,?,?,?,?,?,?)", [(doc, s["idx"], f["cell"], f["row"], f["col"], f["text"], f["status"], f["result"], f["against"]) for f in s["formulas"]])
    db.executemany("insert into edge values (?,?,?,?,?)", [(doc, a, b, k, n) for (a, b, k), n in edges.items()])
    db.execute("insert into built values (?,?,?,null)", (doc, size, len(sheets)))

def build(rebuild=False, limit=None):
    if rebuild and os.path.exists(SHEETS_DB): os.remove(SHEETS_DB)
    db = connect()
    src = sqlite3.connect(DB)
    have = dict(db.execute("select doc, bytes from built"))
    todo = [r for r in src.execute("select id, path, deal, bytes from docs where type='xlsx' order by id") if have.get(r[0]) != r[3]]
    gone = set(have) - {r[0] for r in src.execute("select id from docs where type='xlsx'")}
    for d in gone: forget(db, d)
    if limit: todo = todo[:limit]
    t0, failed = time.time(), 0
    for n, (doc, path, deal, size) in enumerate(todo, 1):
        try: index_workbook(db, doc, deal, size, parse_workbook(os.path.join(SOURCE, path)))
        except Exception as ex:   # a damaged workbook is recorded, not fatal
            failed += 1; forget(db, doc); db.execute("insert into built values (?,?,0,?)", (doc, size, f"{type(ex).__name__}: {ex}"[:200]))
        if n % 500 == 0: db.commit(); print(f"  {n}/{len(todo)}  {time.time() - t0:.0f}s", flush=True)
    db.commit()
    if todo: db.execute("insert into sheetfts(sheetfts) values('optimize')"); db.commit()
    tot = db.execute("select count(*), coalesce(sum(formulas),0), coalesce(sum(ok),0), coalesce(sum(differs),0), coalesce(sum(unsupported),0) from sheet").fetchone()
    print(f"indexed {len(todo) - failed} workbooks ({failed} unreadable) in {time.time() - t0:.0f}s: {tot[0]} sheets, {tot[1]} formulas "
          f"({tot[2]} agree with the number beside them, {tot[3]} differ from it, {tot[4]} not evaluated)", flush=True)
    return len(todo)

def search(q, deal="", page=0, size=20, db=None):
    """Matching sheets, best first, each with its matching rows. [] and an error string if the index is missing."""
    if not os.path.exists(SHEETS_DB): return None, "No spreadsheet index yet. Run: python3 pipeline/sheets.py"
    expr, hl = search_index.parse(q)
    if not expr: return {"total": 0, "matching": 0, "deals": {}, "hits": []}, None
    own = db is None; db = db or connect()
    try:
        rows = db.execute("select f.rowid, -bm25(sheetfts, ?, ?, ?) from sheetfts f where sheetfts match ? order by 2 desc", (*WEIGHTS, expr)).fetchall()
        meta = {i: db.execute("select doc, idx, name, deal, rows, cols, formulas, differs from sheet where id=?", (i,)).fetchone() for i, _ in rows[:5000]}
        deals = collections.Counter(m[3] for m in meta.values() if m)
        keep = [(i, s) for i, s in rows if meta.get(i) and (not deal or meta[i][3] == deal)]
        hits = []
        for i, s in keep[page * size:(page + 1) * size]:
            doc, idx, name, d, nrows, ncols, nf, nm = meta[i]
            body = zlib.decompress(db.execute("select body from sheet where id=?", (i,)).fetchone()[0]).decode()
            rx = re.compile("|".join(f"(?:{h})" for h in hl), re.I)
            matched = [ln for ln in body.split("\n") if rx.search(ln)]
            hits.append(dict(id=i, doc=doc, idx=idx, sheet=name, deal=d, rows=nrows, cols=ncols, formulas=nf, differs=nm, score=round(s, 2), count=len(matched),
                             snippet=" ".join(search_index.snippet(ln.split("\t", 1)[1], hl, width=200, count=1) for ln in matched[:2])))
        return {"total": len(rows), "matching": len(keep), "deals": dict(deals), "hits": hits}, None
    except sqlite3.OperationalError as ex:
        return None, f"Could not read that query: {ex}"
    finally:
        if own: db.close()

# ---------- viewing a sheet ----------
_loaded = collections.OrderedDict()

def load(doc, path):
    """A parsed workbook, kept in memory for the last few opened."""
    if doc not in _loaded:
        _loaded[doc] = parse_workbook(os.path.join(SOURCE, path))
        while len(_loaded) > 6: _loaded.popitem(last=False)
    return _loaded[doc]

GRID_ROWS, GRID_COLS, MATCH_ROWS = 200, 40, 60

def cell_out(v):
    return v if v is None or isinstance(v, (bool, int, str)) else (round(v, 6) if isinstance(v, float) else str(v))

def sheet_view(doc, path, idx, q="", db=None):
    """One sheet: its header, the first rows, the rows matching the query, its formulas with their checks, and the
    workbook's sheets with the links between them."""
    wb = load(doc, path)
    sh = wb.sheets[idx]
    own = db is None; db = db or connect()
    try:
        hr = header_row(sh); hdrs = headers_of(sh, hr)
        ncols = min(sh.maxc, GRID_COLS)
        rows = sorted({r for (r, _) in sh.cells} - {hr})      # the header row is shown as the table header
        row = lambda r: {"r": r, "cells": [cell_out(sh.get(r, c)) for c in range(1, ncols + 1)]}
        rx = None
        if q:
            _, hl = search_index.parse(q)
            rx = re.compile("|".join(f"(?:{h})" for h in hl), re.I) if hl else None
        matched = [r for r in rows if rx and rx.search(" | ".join(show(sh.get(r, c)) for c in range(1, sh.maxc + 1) if sh.get(r, c) is not None))] if rx else []
        formulas = [dict(zip(("cell", "row", "col", "text", "status", "result", "against"), f)) for f in
                    db.execute("select cell, row, col, text, status, result, against from formula where doc=? and idx=? order by row, col limit 600", (doc, idx))]
        counts = dict(db.execute("select status, count(*) from formula where doc=? and idx=? group by status", (doc, idx)).fetchall())
        listing = [dict(idx=i, name=n, rows=nr, cols=nc, formulas=nf, differs=nd) for i, n, nr, nc, nf, nd in
                   db.execute("select idx, name, rows, cols, formulas, differs from sheet where doc=? order by idx", (doc,))]
        edges = [dict(src=a, dst=b, kind=k, n=n) for a, b, k, n in db.execute("select src, dst, kind, n from edge where doc=?", (doc,))]
        has_x = db.execute("select 1 from sqlite_master where name='xref'").fetchone()
        xcounts = dict(db.execute("select sheet, count(*) from xref where doc=? group by sheet", (doc,)).fetchall()) if has_x else {}
        for item in listing: item["xrefs"] = xcounts.get(item["idx"], 0)
        return {"doc": doc, "idx": idx, "name": sh.name, "header_row": hr, "headers": [hdrs.get(c, "") for c in range(1, ncols + 1)], "total_rows": len(rows), "total_cols": sh.maxc,
                "rows": [row(r) for r in rows[:GRID_ROWS]], "matched": [row(r) for r in matched[:MATCH_ROWS]], "matched_total": len(matched),
                "formulas": formulas, "formula_counts": counts, "sheets": listing, "edges": edges}
    finally:
        if own: db.close()

def xrefs_for(doc, idx, db=None):
    """The cross-references of one sheet (see pipeline/xrefs.py), in sheet order. [] if the table has not been built."""
    own = db is None; db = db or connect()
    try:
        if not db.execute("select 1 from sqlite_master where name='xref'").fetchone(): return []
        cols = ("cell", "row", "cell_text", "ref", "kind", "target_doc", "target_sheet", "target_line", "target_heading", "method", "confidence", "note")
        return [dict(zip(cols, r)) for r in db.execute(f"select {', '.join(cols)} from xref where doc=? and sheet=? order by row, cell, ref", (doc, idx))]
    finally:
        if own: db.close()

BIG_NUMBER = re.compile(r"^-?\d{1,3}(?:,\d{3})+(?:\.\d+)?$|^-?\d{5,}$")
IDENT = re.compile(r"^(?=.*\d)[A-Z0-9][A-Z0-9./]{1,}-[A-Z0-9./-]{2,}$")
ENTITY = re.compile(r"\b[A-Z][\w&'.-]+(?:\s+[A-Z][\w&'.-]+)*,?\s+(?:Inc|LLC|Ltd|Corp|Corporation|GmbH|LP|LLP|AG|PLC|Company)\b\.?")

def row_tokens(cells, limit=8):
    """What in a row is worth looking for in the other documents: case and reference numbers, large numbers, company names."""
    out = []
    for v in cells:
        if v is None or isinstance(v, bool): continue
        if isinstance(v, (int, float)):
            if abs(v) >= 10000 and float(v).is_integer(): out += [f"{int(v):,}"] + ([str(int(v))] if abs(v) >= 1_000_000 else [])   # short raw digits match too many unrelated things
            continue
        t = str(v).strip()
        if t.startswith("="): continue
        if re.match(r"^\d{4}-\d{2}-\d{2}", t): continue        # a date is not a reference number
        if IDENT.match(t) or BIG_NUMBER.match(t): out.append(t)
        out += [m.group(0).strip(" ,") for m in ENTITY.finditer(t)]
    seen, uniq = set(), []
    for t in out:
        if t not in seen: seen.add(t); uniq.append(t)
    return uniq[:limit]

# ---------- statistics ----------
_stats_cache = {}

def stats(deal="", db=None):
    """Counts over the whole spreadsheet index, or one deal's workbooks, for the Excel stats tab. Cached until data/sheets.db changes.
    The by-deal table always lists every deal."""
    if not os.path.exists(SHEETS_DB): return None
    stamp = os.path.getmtime(SHEETS_DB)
    if _stats_cache.get("stamp") != stamp: _stats_cache.clear(); _stats_cache["stamp"] = stamp
    if deal in _stats_cache: return _stats_cache[deal]
    own = db is None; db = db or connect()
    try:
        args = (deal,) if deal else ()
        mine = "doc in (select doc from sheet where deal=?)" if deal else "1"       # the workbooks of the chosen deal
        q = lambda sql, a=args: db.execute(sql, a).fetchall()
        workbooks, unreadable = q(f"select count(*), sum(error is not null) from built where {mine}")[0]
        sheets_n, rows_n, formulas_n = q(f"select count(*), coalesce(sum(rows),0), coalesce(sum(formulas),0) from sheet where {'deal=?' if deal else '1'}")[0]
        per_book = collections.Counter()
        for (n, c) in q(f"select sheets, count(*) from built where error is null and {mine} group by sheets"):
            per_book["1" if n == 1 else "2–3" if n <= 3 else "4–5" if n <= 5 else "6–7" if n <= 7 else "8–9" if n <= 9 else "10–14" if n <= 14 else "15–19" if n <= 19 else "20+"] += c
        order = ["1", "2–3", "4–5", "6–7", "8–9", "10–14", "15–19", "20+"]
        sheet_rows = sorted(r for (r,) in q(f"select rows from sheet where {'deal=?' if deal else '1'}"))
        status = dict(q(f"select status, count(*) from formula where {mine} group by status"))
        funcs = collections.Counter()
        for (t,) in q(f"select text from formula where status != 'text' and {mine}"):
            funcs.update(re.findall(r"([A-Z][A-Z0-9.]+)\(", t))
        links = {k: {"workbooks": w, "pairs": p, "references": r} for k, w, p, r in q(f"select kind, count(distinct doc), count(*), sum(n) from edge where {mine} group by kind")}
        linked = q(f"select count(distinct doc), count(*), sum(n) from edge where {mine}")[0]
        by_deal = {}
        for d, w, sh, nf, nd in q("select deal, count(distinct doc), count(*), sum(formulas), sum(differs) from sheet group by deal", ()):
            by_deal[d] = dict(deal=d, workbooks=w, sheets=sh, formulas=nf, differs=nd, linked_workbooks=0, link_pairs=0, references=0)
        for d, w, p, r in q("select s.deal, count(distinct e.doc), count(*), sum(e.n) from edge e join (select distinct doc, deal from sheet) s on s.doc = e.doc group by s.deal", ()):
            by_deal[d].update(linked_workbooks=w, link_pairs=p, references=r)
        xr = None
        if q("select 1 from sqlite_master where name='xref'", ()):
            xr = dict(q(f"select confidence, count(*) from xref where {mine} group by confidence"))
            xr = dict(references=sum(xr.values()), by_confidence=xr, workbooks=q(f"select count(distinct doc) from xref where {mine}")[0][0],
                      documents_cited=q(f"select count(distinct target_doc) from xref where target_doc is not null and {mine}")[0][0])
        data = dict(deal=deal, xrefs=xr, workbooks=workbooks or 0, unreadable=unreadable or 0, sheets=sheets_n, rows=rows_n, median_sheet_rows=sheet_rows[len(sheet_rows) // 2] if sheet_rows else 0,
                    sheets_per_workbook=[{"label": k, "n": per_book[k]} for k in order], formulas=formulas_n,
                    workbooks_with_formulas=q(f"select count(distinct doc) from formula where {mine}")[0][0], formula_status=status,
                    workbooks_with_differs=q(f"select count(distinct doc) from formula where status='differs' and {mine}")[0][0],
                    functions=funcs.most_common(15), links=links,
                    linked_workbooks=linked[0] or 0, link_pairs=linked[1] or 0, references=linked[2] or 0,
                    deals=sorted(by_deal.values(), key=lambda x: -x["workbooks"]), built=time.strftime("%Y-%m-%d %H:%M", time.localtime(stamp)))
        _stats_cache[deal] = data
        return data
    finally:
        if own: db.close()

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--rebuild", action="store_true"); ap.add_argument("--limit", type=int); ap.add_argument("--q")
    a = ap.parse_args()
    if a.q:
        res, err = search(a.q)
        print(err or f"{res['total']} sheets match")
        for h in (res or {}).get("hits", [])[:10]: print(f"{h['score']:7.2f}  {h['deal']}  doc {h['doc']} / {h['sheet']}  ({h['count']} rows)  {h['snippet'][:150]}")
    else:
        build(a.rebuild, a.limit)
