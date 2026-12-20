#!/usr/bin/env python3
"""A trial: one aerospace workbook (LTM adjusted EBITDA bridge) as a Lean 4 file. Every constant is read from a cell, never typed, and says which.
Amounts in $ millions are stored as whole tenths, so no decimals or extra Lean libraries are needed. Each theorem is also checked here in Python,
which is not the same as Lean checking it.

  python3 pipeline/lean_bridge.py          # writes /Users/dc/dealroom/lean/LtmBridge.lean
"""
import os, re, sqlite3, zlib
import sheets
from common import APP, DB, SOURCE

WORKBOOK, DECK = 1382, 43
OUT = os.path.join(os.path.dirname(APP), "lean", "LtmBridge.lean")

def main():
    db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    path, = db.execute("select path from docs where id=?", (WORKBOOK,)).fetchone()
    wb = sheets.parse_workbook(os.path.join(SOURCE, path))
    consts, values, theorems = [], {}, []

    def cell(name, sheet, ref, key=None):
        """A constant from one cell; `key` is the line id expected in column A of that row, so a moved row cannot pass silently."""
        sh = wb.sheet(sheet)
        m = re.fullmatch(r"([A-Z]+)(\d+)", ref)
        col, row = sheets.col_num(m[1]), int(m[2])
        v = sh.get(row, col)
        if key and str(sh.get(row, 1)) != key: raise SystemExit(f"{sheet}!{ref}: expected line {key}, found {sh.get(row, 1)}")
        if not isinstance(v, (int, float)): raise SystemExit(f"{sheet}!{ref} is not a number: {v!r}")
        units = name.startswith("u_")
        n = round(v if units else v * 10)
        if abs(n - (v if units else v * 10)) > 1e-6: raise SystemExit(f"{sheet}!{ref}={v} has more decimals than tenths")
        values[name] = n
        consts.append(f"def {name} : Int := {lit(n)}   -- {sheet}!{ref}" + (f" ({key})" if key else "") + ("" if units else f", ${v}M"))

    def lit(n): return str(n) if n >= 0 else f"({n})"

    def theorem(name, lhs, rhs, why):
        ev = lambda e: eval(e.replace("/", "//"), {"__builtins__": {}}, values)
        if ev(lhs) != ev(rhs): raise SystemExit(f"{name} is FALSE: {lhs} = {ev(lhs)}, {rhs} = {ev(rhs)}")
        theorems.append(f"/-- {why} -/\ntheorem {name} : {lhs} = {rhs} := by decide")

    L, R, A, C, F, P = "LTM Bridge", "Reconciliation", "EBITDA Add-Back", "Checks", "FY23 Valuation Bridge", "Program Reserve Source"
    cell("excluding", L, "E3", "LTM-001"); cell("rateCap", L, "E5", "LTM-010"); cell("renton", L, "E6", "LTM-020"); cell("freight", L, "E7", "LTM-030")
    cell("belfast", L, "E8", "LTM-040"); cell("addBacks", L, "E9", "LTM-090"); cell("adjusted", L, "E11", "LTM-100")
    cell("recAdjusted", R, "D2", "REC-001"); cell("recRateCap", R, "D3", "REC-010"); cell("recRenton", R, "D4", "REC-020"); cell("recFreight", R, "D5", "REC-030")
    cell("recBelfast", R, "D6", "REC-040"); cell("recAddBacks", R, "D7", "REC-090"); cell("recExcluding", R, "D8", "REC-100")
    cell("tabAddBacks", A, "D9", "EBITDA-090"); cell("cascade", A, "D10", "EBITDA-095"); cell("withCascade", A, "D11", "EBITDA-100")
    cell("checkAddBacks", C, "D2", "CHK-001"); cell("checkAdjusted", C, "D3", "CHK-002")
    cell("fy23Start", F, "E2", "VAL-001"); cell("blockLoss", F, "E4", "VAL-010"); cell("belfastLoss", F, "E5", "VAL-020"); cell("lossTotal", F, "E6", "VAL-090"); cell("fy23Normalized", F, "E7", "VAL-100")
    cell("u_first", P, "F3"); cell("u_last", P, "F4"); cell("u_total", P, "F5"); cell("u_delivered", P, "F6"); cell("u_remaining", P, "F7")

    theorem("add_backs_sum", "rateCap + renton + freight + belfast", "addBacks", "The four listed add-backs make the subtotal.")
    theorem("bridge_ties", "excluding + addBacks", "adjusted", "Starting metric plus add-backs is the seller-adjusted EBITDA.")
    theorem("reconciliation_mirrors_bridge", "recRateCap + recRenton + recFreight + recBelfast", "-addBacks", "The Reconciliation tab removes the same amounts.")
    theorem("reconciliation_ties", "recAdjusted + recAddBacks", "recExcluding", "Reconciliation arithmetic.")
    theorem("same_start_on_both_tabs", "recExcluding", "excluding", "Starting metric agrees between tabs.")
    theorem("same_end_on_both_tabs", "recAdjusted", "adjusted", "Ending metric agrees between tabs.")
    theorem("add_back_tab_agrees", "tabAddBacks", "addBacks", "The add-back tab carries the same subtotal.")
    theorem("checks_tab_add_backs", "checkAddBacks", "addBacks", "The workbook's own expected value.")
    theorem("checks_tab_adjusted", "checkAdjusted", "adjusted", "The workbook's own expected value.")
    theorem("cascade_memo", "tabAddBacks + cascade", "withCascade", "Memo subtotal including the Cascade event add-back.")
    theorem("block_loss_sum", "blockLoss + belfastLoss", "lossTotal", "FY23 forward-loss charges.")
    theorem("fy23_normalized", "fy23Start + lossTotal", "fy23Normalized", "FY23 normalized EBITDA before block-loss charges.")
    theorem("block_7_units", "u_last - u_first + 1", "u_total", "Units 6,001 to 7,200 are the block's total.")
    theorem("block_7_remaining", "u_total - u_delivered", "u_remaining", "Units left at 31 December 2023.")

    # the same bridge as stated in a slide deck in the data room, in dollars
    deck = zlib.decompress(db.execute("select text from docs where id=?", (DECK,)).fetchone()[0]).decode()
    deck_name = db.execute("select name from docs where id=?", (DECK,)).fetchone()[0]
    stated = {int(x.replace(",", "")) for x in re.findall(r"\$\(?(\d{1,3}(?:,\d{3}){2,})\)?", deck)}
    for name, key in (("deckRateCap", "rateCap"), ("deckRenton", "renton"), ("deckFreight", "freight"), ("deckBelfast", "belfast"), ("deckAddBacks", "addBacks"), ("deckAdjusted", "adjusted"), ("deckExcluding", "excluding")):
        want = abs(values[key]) * 100_000
        if want not in stated: print(f"not in the deck: {key} = ${want:,}"); continue
        sign = -1 if values[key] < 0 else 1
        values[name] = sign * want
        consts.append(f"def {name} : Int := {lit(sign * want)}   -- {deck_name}, ${want:,} (document {DECK})")
        theorem(f"deck_agrees_{key}", name, f"{key} * 100000", "The deck states the same amount as the workbook.")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        f.write("/-\n  LTM adjusted EBITDA bridge, as a set of checkable statements. Generated by review-app/pipeline/lean_bridge.py.\n"
                f"  Source: {path}\n  Amounts are tenths of $1 million (1673 means $167.3M) except the deck constants, which are dollars, and u_ constants, which are units.\n"
                "  A proof here shows the figures are consistent with each other, not that they are right.\n-/\n\n" + "\n".join(consts) + "\n\n" + "\n\n".join(theorems) + "\n")
    print(f"{len(consts)} constants, {len(theorems)} theorems -> {OUT}")

if __name__ == "__main__":
    main()
