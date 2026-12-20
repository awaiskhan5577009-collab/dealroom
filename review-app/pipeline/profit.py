#!/usr/bin/env python3
"""Yearly revenue, production cost, expenses and profit by product line, read from the saved scan.

Reads data/docs.db only (no source files). Finds workbooks holding a
"Product Line | Metric | ... | FY2023E ..." table, checks the arithmetic, and
compares with full-year product profitability reports.
  python3 pipeline/profit.py            # text table
  python3 pipeline/profit.py --json
"""
import json, re, sqlite3, sys, zlib
from common import DB

def cells(line):
    return [c.strip() for c in line.split("|")]

def tables(text):
    """(sheet, header cells, row dicts) for every sheet in a saved workbook."""
    for block in text.split("## ")[1:]:
        sheet, *lines = block.rstrip("\n").split("\n")
        if len(lines) > 1:
            head = cells(lines[0])
            yield sheet, head, [dict(zip(head, cells(l))) for l in lines[1:]]

def number(s):
    try: return float(str(s).replace(",", "").replace("$", ""))
    except ValueError: return None

def bucket(metric):
    m = metric.lower()
    if re.search(r"ebitda|operating (profit|income)|contribution", m): return "profit"
    if re.search(r"cogs|cost of (goods|sales|revenue)|production cost", m): return "production"
    if re.search(r"r&d|sg&a|operating expense", m): return "expenses"
    if re.fullmatch(r"(net )?(revenue|sales)", m): return "revenue"

def build(db_path=DB):
    db = sqlite3.connect(db_path)
    forecasts, actuals = [], []
    for deal, path, blob in db.execute("select deal, path, text from docs where type='xlsx' order by path"):
        text = zlib.decompress(blob).decode()
        if "Product Line" in text and "Metric" in text:
            for sheet, head, rows in tables(text):
                years = {h: m[1] + m[2] for h in head if (m := re.match(r"FY ?(20\d\d)([AEFB]?)\b", h))}
                metric_col = next((h for h in head if h.startswith("Metric")), None)
                line_col = next((h for h in head if h.startswith("Product Line")), None)
                if not (years and metric_col and line_col): continue
                products = {}
                for r in rows:
                    key = bucket(r.get(metric_col, ""))
                    if not key: continue
                    for col, year in years.items():
                        v = number(r.get(col, ""))
                        if v is None: continue
                        rec = products.setdefault(r[line_col], {}).setdefault(year, {})
                        rec[key] = round(rec.get(key, 0) + v, 2)
                        rec.setdefault("parts", {})[r[metric_col]] = v
                complete = {p: y for p, y in products.items()
                            if all({"revenue", "production", "expenses", "profit"} <= set(v) for v in y.values())}
                if complete:
                    mismatches = [f"{p} {y}: revenue - production - expenses = {v['revenue'] - v['production'] - v['expenses']:.1f}, reported profit {v['profit']}"
                                  for p, ys in complete.items() for y, v in ys.items()
                                  if abs(v["revenue"] - v["production"] - v["expenses"] - v["profit"]) > 0.2]
                    forecasts.append({"deal": deal, "path": path, "sheet": sheet, "products": complete,
                                      "mismatches": mismatches, "priorActuals": prior_actuals(text)})
        if re.search(r"/fy20\d\d-product-profitability-report", path):
            actuals += actual_report(deal, path, text)
    db.close()
    return {"forecasts": forecasts, "actuals": actuals}

def prior_actuals(text):
    """The forecast workbook's own historical net revenue column(s), e.g. FY2022A."""
    out = {}
    for sheet, head, rows in tables(text):
        cols = {h: h.split()[0] for h in head if re.match(r"FY20\d\dA\b", h)}
        if sheet != "Product_Revenue" or not cols: continue
        for r in rows:
            if r.get("Revenue Measure (text)") == "Net revenue":
                for col, year in cols.items():
                    if (v := number(r[col])) is not None:
                        out.setdefault(r["Product Line (text)"], {})[year] = v
    return out

def actual_report(deal, path, text):
    year = "FY" + re.search(r"/fy(20\d\d)-", path)[1] + "A"
    for sheet, head, rows in tables(text):
        if sheet != "Product Profitability Summary": continue
        col = lambda pat: next((h for h in head if re.search(pat, h, re.I)), None)
        name, net, cogs = col(r"^Product Name"), col(r"^Net Sales"), col(r"^Product COGS")
        if not (name and net and cogs): continue
        return [{"deal": deal, "path": path, "year": year, "product": r[name],
                 "revenue": number(r[net]), "production": number(r[cogs]),
                 "grossProfit": round(number(r[net]) - number(r[cogs]), 2)}
                for r in rows if r.get("Row Type (text)") == "Product Detail"]
    return []

if __name__ == "__main__":
    data = build()
    if "--json" in sys.argv:
        print(json.dumps(data, indent=2)); sys.exit()
    for f in data["forecasts"]:
        print(f"{f['deal']}\n  {f['path']} [{f['sheet']}]  $ millions, arithmetic mismatches: {len(f['mismatches'])}")
        for p, years in f["products"].items():
            for y, v in years.items():
                print(f"    {p:10} {y}  revenue {v['revenue']:8.1f}  production {v['production']:7.1f}  expenses {v['expenses']:7.1f}  profit {v['profit']:7.1f}")
    for a in data["actuals"]:
        print(f"  actual {a['product']:10} {a['year']}  revenue {a['revenue']:8.1f}  production {a['production']:7.1f}  gross profit {a['grossProfit']:7.1f}")
    if not data["forecasts"]: print("No product-line profit table found in the saved scan.")
