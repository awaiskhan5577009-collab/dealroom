# Homework: Data Room Red-Flag Review

**Time:** 4 to 6 hours. **Work alone.** **Hand in:** two files, named exactly as below.

## The scenario

A private equity buyer is about to sign a deal to acquire an environmental-services company. You are on the buyer's diligence team. The seller's data room has been delivered, and the partner wants to know before signing what could cost the buyer money, delay the deal, or kill it.

Your job is to read the data room, find the red flags, and report them.

## The data room

All 13 documents are in [`homework/red-flag-review/documents/`](homework/red-flag-review/documents/):

| Type | Files |
|---|---|
| Deal | `confidential-information-memorandum.docx`, `executed-loi.docx` |
| Financial | `qoe-data-request-response.xlsx`, `credit-agreement-summary.docx` |
| Commercial | `customer-contract-summary.xlsx` |
| Legal and regulatory | `litigation-regulatory-summary.docx`, `environmental-permit-schedule.docx`, `phase-ii-esa-executive-summary.docx` |
| People | `employee-benefits-summary.docx`, `employment-agreements-summary.docx` |
| Structure and assets | `org-chart-equity-structure.docx`, `real-property-lease-schedule.docx`, `insurance-program-summary.docx` |

Use only these documents. Do not look up the real companies, cases or statutes behind them, and do not use outside facts to fill gaps. If the data room does not say something, say that it does not.

## What a red flag is

A red flag is something in the data room that could change the price, the structure, the timing or the decision to do the deal. Three kinds are worth your time:

1. **A number that does not tie.** Two documents give different figures for the same thing, or a schedule does not add up to its own total.
2. **A document that contradicts or undercuts another.** One says a thing is fine, another shows a risk the first leaves out.
3. **An exposure that is not priced in.** A liability, a dependency, a consent or a deadline that nothing in the seller's story accounts for.

Not every oddity is a red flag, and a long list of minor points is worse than a short list of real ones. Say which matters most and why.

## What to hand in

### 1. `red-flag-memo.docx`

A memo to the deal partner, at most **6 pages**. It must have:

- **Bottom line (first half page):** would you sign, sign with conditions, or not sign, and the three issues that drive that answer.
- **Findings,** most serious first. For each one:
  - what you found, in two or three sentences;
  - the source: file name and the sheet, table or section it came from;
  - the dollar amount or other number involved, with your arithmetic shown;
  - why it matters to the buyer;
  - what you recommend: a price change, a condition to closing, an indemnity, a further question to the seller, or walking away.
- **What you could not tell:** questions the data room does not answer and what you would ask for.

### 2. `red-flag-tracker.xlsx`

One row per finding, with these columns:

| Column | What goes in it |
|---|---|
| ID | `RF-01`, `RF-02`, and so on, matching the memo |
| Category | Financial, Commercial, Legal, Environmental, Employment, Insurance, Structure, or Other |
| Issue | One line |
| Source | File name and sheet, table or section |
| Amount (USD) | A number, or blank if there is none |
| Severity | High, Medium or Low |
| Recommended action | Price, condition, indemnity, ask the seller, or walk |
| Open question | What you still need to know |

Use real number cells for amounts, not text. Keep the tracker consistent with the memo: every row in the tracker appears in the memo, and every finding in the memo has a row.

## How you will be graded (100 points)

| Points | What it measures |
|---|---|
| 40 | **Findings.** How many of the real issues in the data room you found, and how many of your findings are real. Wrong or invented findings lose points. |
| 20 | **Numbers.** The amounts are right, and the arithmetic is shown and can be followed. |
| 15 | **Sources.** Each finding names the document and the place in it, so a reader can check you in under a minute. |
| 15 | **Judgment.** Severity is sensible, the most serious issues come first, and the recommendations are specific and proportionate. |
| 10 | **Writing and format.** Clear, within the page limit, tracker and memo agree, files named correctly. |

A finding counts only if it is supported by the documents. A confident claim that the documents do not support costs more than leaving it out.

## Hints

- Read the CIM first. It is the seller's story, and the rest of the data room is where you test it.
- Open the spreadsheets and look at every sheet, including notes at the bottom and hidden rows. Check totals and formulas against the figures quoted elsewhere.
- Keep a running list of "A says X, B says Y" as you read. Those pairs are where most findings come from.
- For every number you put in the memo, be able to say which cell or paragraph it came from.
- Do not stop at the first problem in a document. Most files hold more than one.

## Rules

- You may use any tool to read the files: Word, Excel, Python, search.
- If you use an AI assistant, say so in one line at the end of the memo and state what you used it for. You are still responsible for every claim, and you must check each one against the source before you hand it in.
- Do not share your findings with other students.
