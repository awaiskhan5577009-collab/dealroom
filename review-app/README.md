# Data room cluster review

Saved scan results are reused; see `scan.md` before scanning anything.

    pip install -r requirements.txt     # needs LibreOffice for Word/PowerPoint rendering
    python3 pipeline/scan.py            # reads only new or changed files
    (cd web && npm install && npm run build)
    python3 server.py                   # http://localhost:8765

Keys: ← → previous/next document, [ ] previous/next cluster, - = zoom (when focus is outside the document).

`data/` and `cache/` hold full document text and renderings. Keep them local.

## Risk checks

    python3 pipeline/risks.py            # bounded loop of checks; rounds saved in data/risk_runs/<run id>/
    python3 pipeline/risks.py --verify   # rerun and compare every round
    python3 pipeline/test_risks.py       # planted problems plus a clean control

Run ids are fingerprints of the input documents, the code and the settings. Results are leads for a person to check.

Document-comparison checks are in `pipeline/compare_docs.py` (tests: `pipeline/test_compare.py`). Scores: `scoring/heldout.md` (new checks) and `scoring/scoring.md` (earlier leads).

## Search

    python3 pipeline/search_index.py            # BM25 index of every document, data/search.db (new or changed files only)
    python3 pipeline/search_index.py --q 'HO-14327'   # try a query in the terminal
    python3 pipeline/test_search.py

The "Search" tab ranks all documents with SQLite FTS5 `bm25()` (file name weighted 10x body), with stemming, "phrases", `OR`, `-exclude`, `prefix*`, deal and type filters, highlighted snippets and a preview. `scan.py` refreshes the index. No model calls.

## Knowledge graph

`kg_schema.yaml` defines node types, edge types, extraction patterns, identity rules, constraints and the main query. `pipeline/kg.py` reads it and refuses to run if it is inconsistent.

    python3 pipeline/kg.py --all           # writes data/kg/<deal>.json, no model calls
    python3 pipeline/test_kg.py            # planted consent gap plus clean control

Questions the graph answers (gaming deal; the first three are saved views in the tab):

| Question | Gaming result |
|---|---|
| Case or investigation numbers that appear in no schedule | 10 of 17 (6 of 13 before workbooks were added). The biggest is HO-14327, in 10 documents |
| Counterparties named in both dispute documents and live contracts | Ostmark (8 dispute, 17 contract), Helion Ridge (3, 12), Yamato (2, 20). A dispute with someone you still depend on |
| Concentration: who is named in the most documents | Yamato 246, Helion Ridge 194, Ostmark 171, Photon Grid 133 (175, 131, 146, 103 before workbooks were added). These are the key dependencies |
| Large dollar figures that no schedule contains | Too noisy to use yet (958). It does include Ostmark's $180M claim, which appears in 38 documents |

These are leads for a person to check, not findings.

The "Unaddressed consents, all deals" button in the Knowledge graph tab lists, for every deal, the counterparties with a consent clause that are not on the schedule and have no consent request, with the clause sentence and a highlighted document preview. "Show in graph" jumps to that company.

The "Knowledge graph" tab draws a force-directed view of a chosen deal (overview, consent gaps, matters, name search). The "DeepSeek one-deal results" tab shows the scorecard and findings from `scoring/llm_gaming.py` (same numbers as `../1deal_results.md`).

## Consent cases

The "Consent cases" tab runs a loop over each unaddressed consent (145 across 10 deals) and records what the data room says about it. `pipeline/consent_loop.py` needs `data/kg/` and `data/search.db`; `scan.py` runs it after the search index. No model calls.

    python3 pipeline/consent_loop.py --all      # writes data/consents/<deal>.json (about 40 s)
    python3 pipeline/test_consent_loop.py       # 17 tests

For each counterparty the loop runs up to four rounds and stops early once a case is resolved or a round adds no new documents:

1. BM25 search for its name (legal suffix removed, then first two words) next to consent, waiver, estoppel, "no objection", approval.
2. The contract's title and file-name words with "amendment", the name with "change of control" and "assignment", and affiliates (companies sharing the first word; their evidence is shown but never resolves a case).
3. Graph hop: documents the knowledge graph links to the company that have a consent-like file name.
4. Contract and docket numbers found in what it has read so far.

Each sentence near the name is classified by rules: grants or waives, says consent is not given, requests, or deletes the clause (amendments only). A company's own board resolutions, conditional wording ("if X gives consent"), consents about something other than an assignment or change of control, and unsigned or proposed forms do not count as grants. The same request rule feeds `pipeline/kg.py`: a company that a letter, notice or email asks for consent counts as requested, so it leaves the unaddressed list (150 became 145). A schedule that names the company counts as `scheduled`, which exposes a spelling difference between the graph and the schedule.

Results: scheduled, granted, not required (an amendment deletes the clause, or every clause gives the right to the deal's own side), requested with no reply found, conflicting, withheld or reserved, open. **Open means nothing was found, which can also mean the data room is incomplete.** Each case opens in its own closable tab with the clause, the evidence in a highlighted preview, a graph around the counterparty, the loop's log, and a box to set the result yourself. Your result is kept in `data/consents/overrides.json` and survives a rerun.

Not handled: whether a consent has expired, whether it covers this exact transaction, signatures (only a few phrases mark a form as unsigned), and scanned documents. Rules are tuned on these 12 deals by reading output, with no labelled answers, so treat the counts as leads.

## Spreadsheets

The "Spreadsheets" tab searches the 8,795 workbooks sheet by sheet (96,516 sheets). `pipeline/sheets.py` builds `data/sheets.db`; `scan.py` refreshes it, re-reading only new or changed workbooks. No model calls.

    python3 pipeline/sheets.py              # about 105 s for everything
    python3 pipeline/sheets.py --q 'dissenting shares'
    python3 pipeline/test_sheets.py         # 14 tests on synthetic workbooks

- **Search.** One BM25 entry per sheet: sheet name x10, column headers x5, every row as "header: value" pairs (numbers also in comma form, so `1,386,412` finds `1386412`). A hit is a sheet with its matching rows. Opening it shows those rows and the sheet from the top.
- **Formulas.** Only 5 workbooks hold real formulas. About 185,000 formulas (3,298 workbooks) are *text* in cells, either as the cell's content or in a "Formula / Source" column beside the number they describe. They are read from there. Another 24,000 cells start with "=" but are sentences, and are labelled as descriptions.
- **Checks.** Each formula is computed from the values stored in the workbook (arithmetic, SUM, COUNT/COUNTA, COUNTIF(S), SUMIF(S), AVERAGE, MIN/MAX, ROUND, IF, IFERROR, XLOOKUP, INDEX, other sheets, whole columns, Table[Column]). Result: 29,067 agree with a number in the same row, 59,867 computed with nothing to compare, 432 differ, 15,019 error when computed, 56,191 not evaluated (LET/LAMBDA/SEQUENCE, named ranges, `[@Column]` row references, DATE, HYPERLINK and others). A formula is compared with a number only in a column headed "Formula" or "Source". **A difference is a lead, not an error in the workbook**: in a sample of 7, six were formulas over a detail sheet that holds no rows (the workbook shows only a sample of the data the total covers), and one (an NWC sum, 4.49bn against 1.99bn stated) looked real.
- **Links between sheets.** 105,503 links in 6,956 workbooks, from formulas that name another sheet or table and from "Related Tab" columns. The "Workbook graph" view draws them.
- **Excel stats tab.** Counts over the whole index: workbooks, sheets per workbook, formula results, most used functions, where links come from (formula or Related Tab, always within one workbook), and a table by deal. Served from `/api/sheets/stats`.
- **Related documents.** Click a row to look up its reference numbers, large numbers and company names in the other documents of the same deal.

Not handled: merged cells, cell styles and number formats (dates stored as serial numbers show as numbers), charts, hidden sheets, and workbooks that exceed 150,000 characters per sheet (the rest is not searched). The knowledge graph still does not read spreadsheets.

### Workbooks in the knowledge graph

`pipeline/kg.py` also reads the 8,795 workbooks. Each is a Document of kind `workbook`, with MENTIONS edges to the companies and HAS_MATTER edges to the case numbers its text names. Every sheet that refers to another sheet (a formula or a Related Tab column), or holds a formula that differs from the number beside it, is a `Sheet` node: Document -HAS_SHEET-> Sheet, and Sheet -REFERS_TO-> Sheet within one workbook. It needs `data/sheets.db` (`pipeline/sheets.py`) and is skipped if that file is missing.

Workbooks are read after the deal's own parties are decided from the Word and email documents alone, and they never feed consent clauses or consent requests, so the 145 unaddressed consents did not change. They do change counts that were based on documents named: companies nearly doubled and matters went up in some deals (gaming 13 to 17, pharma 78 to 161), which is why the numbers above moved. Dollar amounts are not read from workbooks. Two saved views in the Knowledge graph tab: "Workbooks with linked sheets" and "Sheets whose formulas differ".

### Excel groups

The "Excel groups" tab groups the workbooks by company and year: the 12 deals on the left, the groups of the chosen deal on the right (company or company group, year, number of workbooks, the company names in it), with a year filter, a company filter, a switch for grouping names that share a first word (on by default; off keeps every company name as its own group, e.g. oil and gas goes from 106 to 147 groups), and the workbooks of a group listed and previewed. The deal is shared with the Spreadsheets and Excel stats tabs.

    python3 pipeline/xlsx_clusters.py        # about 30 s, writes data/xlsx_clusters.json
    python3 pipeline/test_xlsx_clusters.py   # 12 tests

Company: the one a workbook is most about. Every company name in its text is counted and weighted by how rare it is among the deal's workbooks (so the target's own name does not win everywhere); a name that is also in the file name counts 1.5 times; a workbook with no name in its text takes one from its file name. Names are merged on their first two words, and when three or more names in a deal share a first word (Cottonwood Retail Operations, Cottonwood Companies, ...) they become one group named by that word. Year: the last year from 2015 to 2025 in the file name, else the most common such year in its dates; years outside that range (expiry, founding, forecasts) are ignored. 8,795 workbooks make 1,285 groups; 41 have no company and 1 has no year. A workbook is put with one company only, so one about several (a register of holders, a comparison of subsidiaries) lands with whichever is named most, and the merge on a first word can join companies that are unrelated beyond a shared name. The two workbooks of the red-flag review set are in the tab and the export too, as a 12th deal.

### Agent-readable export of the Excel groups

`python3 pipeline/export_clusters.py` writes the Excel groups to `/Users/dc/dealroom/cluster/` (12 deal files, 1,285 group files, about 45 MB; `--out DIR` changes the place, `--no-merge` keeps every company name as its own group):

    cluster/README.md                          how an agent should read the folder
    cluster/index.json                         every deal with its folder and largest groups
    cluster/<deal>.json                        the whole deal in one file (12 of these): every group, one line each, with its workbooks' names, paths and sheet names
    cluster/<deal>/index.json                  the groups of one deal
    cluster/<deal>/<company>-<year>.json       one group: summary, then one line per workbook

A group file gives, for each workbook, the absolute path of the .xlsx file, its sheets (rows, columns, column headers), the links between its sheets, and its formula counts. The header of a file is indented and each workbook is one line of JSON, so an agent can read the summary and then any range of lines; the biggest group is 2.2 MB, so a large group is meant to be searched, not read whole. Run again after `xlsx_clusters.py` or `sheets.py`; an earlier export is replaced. 4 tests in `test_export_clusters.py`.

The 12 deal files also hold a `summary` (counts, years, the main company, a plain-language `summary_text`) and `involved_companies`: the company names found in the folder names, one line each, largest first, with how many groups (years) the name is in within the deal (`duplicates.groups_in_this_deal`), and for names that also appear in other deals the count and the path of each of those deal files. `role_in_knowledge_graph` says deal_party or counterparty when the deal's knowledge graph has the same name (111 of 114 in the gaming deal). `cluster/company_index.json` is the same information as a hashmap keyed by company name (lower case, legal suffix removed): 1,035 names, of which 8 are in more than one deal. Matching is by exact name; first pass only, and a few names are not companies (California AG, CA AB, Connecticut Combined Corporation). 11 tests in `test_export_clusters.py`.

## Folder cluster summaries

`python3 pipeline/folder_clusters.py` clusters the files of every data-room folder (628 folders, all 37,636 files) by the longest phrase their names share and writes a summary JSON for each cluster to `/Users/dc/dealroom/summaries/` (233 MB, 6,824 cluster summaries, 1,678 of them sub-clusters; about 65 s; `python3 pipeline/folder_clusters.py tables` first reads the 383,620 Word tables once, 46 s). No model calls.

    summaries/index.json                                  every deal, folder and cluster
    summaries/clusters.jsonl                              one line per cluster, for grep
    summaries/<deal>/<folder>/summary.json                the folder: its clusters, unclustered files, the phrase all its files share
    summaries/<deal>/<folder>/summary_<phrase>.json       one cluster, e.g. summary_master-transfer-agreement.json

Clustering: a folder's file names are split into words; the word sequence shared by the most files, weighted by how informative its words are ("agreement" alone is not), starts a cluster, which is then named by the longest sequence all its files share (`master transfer agreement`). A cluster of 8 or more files is split again by a longer phrase that adds a content word (`committee minutes` into `audit committee minutes`, `compensation committee minutes`; a month alone does not split). 96% of files are in a cluster.

A cluster file holds a `summary` (text taken from the documents: no model wrote it), `similarities` (headings, sentences, companies, numbers, and for workbooks shared sheet names and column headers), `differences` (per document: its distinguishing words and what appears only in it), `numbers` (dollar amounts, percentages, quantities, each with a link to the line), `tables` (Word tables: counts, the largest with header and first rows, layouts that repeat), `figures` (images and captions), `excel` (workbooks, sheets, formulas with status and a link to the sheet data, documents their cells cite) and `members`. A `link` has `doc_id`, `line`, a `preview` address that highlights the phrase, and for sheets a `sheet_api` address.

The Summaries tab shows them (deal, folder, cluster, with a preview of the cited document) and searches them with BM25 (`/api/summaries/search?q=`); `summaries/README.md` tells an agent how to read the folder. 13 tests in `test_folder_clusters.py`. Limits: clusters come from file names only; figures are numbers written with $, % or a unit; only Word tables are read as tables (a workbook's sheets are under `excel`); the narrative is extractive, so it quotes rather than explains.

### Model summaries of clusters: instructions and estimate (nothing sent)

`python3 pipeline/llm_summaries.py` records, for every cluster, the instruction a query would carry, in `/Users/dc/dealroom/summaries_llm/` (`instructions.jsonl`, `instruction_template.md`, `estimate.json`). The query layout is: system message, then the documents as context at the top, then the instruction. The file contains no network code and reads no API key. Model: `z-ai/glm-5.3:free` through OpenRouter, $0 in and out (checked 2026-12-15; check again before sending). Free models are capped at 20 requests a minute and 50 a day, or 1,000 a day with 10 or more credits bought, so 6,824 queries take 137 days or 7 days. Requests are recorded in batches of 10 clusters (`batches.jsonl`): 683 requests, 14 days at 50 a day or 1 day at 1,000. `python3 pipeline/llm_send.py --batch N --send` sends one batch and writes a checked review file to `summaries_llm/runs/` (a first test at 20 per request mixed facts between clusters). Without `--send` it only saves the prompt. The model always reasons; send `reasoning.effort` = `low` (the lowest it offers). The key is in the environment variable `OPEN_ROUTER_KEY`; on 2026-12-15 its account was on the free tier (50 free requests a day).

## Task queries

The "Task queries" tab works through the queries of a deal's `task.json` (aerospace-vertical-integration: 498, the titles of its criteria). Nothing runs until a Run button is pressed. `pipeline/query_agent.py` records every step (at most 10 per query) as it happens: each search, each file read with the characters read, a summary of the part, the result, and whether the data was sufficient. A query with no answer after 10 steps is marked unanswerable. Each file read gets `query_runs/<deal>/summaries/summary_<file>.json`; reading it again adds the part re-read and its summary. The grading text of a criterion holds the expected answer and is never given to the search.

Two ways to run: `extractive` (no model, nothing leaves the computer; quotes sentences sharing the query's words and never claims an answer) and `glm` (`z-ai/glm-5.3:free` through OpenRouter with `OPEN_ROUTER_KEY`; one request per step, 50 free requests a day). Tests on a made-up data room: `python3 pipeline/test_query_agent.py`. Server on a second port: the `review-app-queries` launch configuration (8766).
