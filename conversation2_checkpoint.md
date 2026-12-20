# Conversation checkpoint 2

Continues `conversation1_checkpoint.md` (which covers the work up to the DeepSeek one-deal run, its results and its prompts).
Saved 2026-12-15. Your messages are verbatim. Claude's replies are condensed from the session record, not word for word.
No keys or secrets are included. Document text from the data room is not copied here.

## 1. Plan for cheaper LLM use

**You:** suggest tools I can run locally to reduce the prompts sent to the LLM and sugggest a multihop strategy which we can gate at each hop to decide whether to continue or not. Suggest the gate and if the gate passes we can pay for the cost of the additional LLM call. Do not submit any LLM requests or prompts write this as plan_after1deal.md

**Claude:** wrote `plan_after1deal.md`: local tools (BM25 selection, regex and fuzzy matching, a quote checker) to cut what is sent, and a hop-by-hop plan where each hop has an estimated cost, a cap and a gate that must pass before paying for the next call. No LLM requests were sent.

## 2. Rerun the cut-off documents

**You:** rerun the 46 cut-off documents with a higher length limit.

**Claude:** reran 46 answers that hit the length limit, at a limit of 32,000. All 46 completed. Score on the gaming deal: 72 of 608 criteria (11.8%), against 66 (10.9%) for the first run. The union of both runs is 80 (13.2%). Extra cost $0.16. Only 3 rerun findings cite the 46 documents, so most of the change is run-to-run variation.

## 3. Knowledge graph without LLMs

**You:** how to build a knowledge graph? use python code and not LLMs

**Claude:** built a prototype in `pipeline/kg.py`: regular-expression extraction of companies, matters, amounts and consent language; fuzzy name merging; a JSON export per deal.

**You:** what is the status of hte knowledge graph? how do you specify a knowledge graph?

**Claude:** gave the status and explained that a graph is specified by node types, edge types, extraction rules and constraints. Offered to write them as a schema file.

**You:** Yes, write the schema file and create a react app with a force directed graph representingthe knowledge graph and create a ui in sa separate tab for 1deal_results.md.

**Claude:** wrote `kg_schema.yaml`, added the "Knowledge graph" tab (force-directed, d3-force) and the "DeepSeek one-deal results" tab.

**You:** what defines the clusters and edges and nodes?

**Claude:** explained that they come from hand-written rules and thresholds in the schema and the builder.

**You:** Yes, fix names

**Claude:** replaced a hand-kept list of name fixes with data-driven merging of names that share a title prefix.

**You:** Yes, check why rail isn't matching

**Claude:** found that rail's schedule is a single merger agreement with no consent list, and that consents are tracked in "Required Third-Party Consents" letters. Added a "requested" status and a "no consent list found" state. Rail's 215 false gaps went away.

## 4. What the graph is for

**You:** what am I looking for with the knowledge graph? besides consent contracts

**You (mid-turn):** how dires it help the query process

**Claude:** gave three example questions for the gaming deal: matters not on any schedule, counterparties in both a dispute and a live contract, and who is named most.

**You:** Yes, do both

**Claude:** made the three questions saved views in the Knowledge graph tab, each with a table. Fixed trailing punctuation that split matter numbers (gaming matters fell from 25 to 13). Dispute documents are drawn as triangles. Results on gaming: 6 of 13 matters not on a schedule (HO-14327 in 10 documents); Ostmark (8 dispute, 17 contract), CT Corporation, Helion Ridge, Yamato, Haverford; Yamato named in 175 documents, Ostmark 146. These are leads, not findings.

## 5. README table

**You:** put [a four-row table of the three saved views plus a large-dollar-figures row] in readme

**Claude:** added it to `review-app/README.md`. Changed the first row to the rebuilt numbers (6 of 13, 10 documents). Said the dollar-figure row had not been re-checked after the rebuild.

## 6. Reuters

**You:** reuters

**Claude:** asked what was meant.

**You:** Search data room

**Claude:** found "Reuters" in 25 documents in 7 deals (rail 8, pharma 5, restaurant 5, sports 3, aerospace 2, gaming 1, grocery 1). Most mention Reuters as an exchange-rate or price source, or Thomson Reuters as a software vendor. "Reuter" as a surname appears in pharma and in one patent file. None looked like a diligence issue.

## 7. Search engine

**You:** build a search engine ui and a bm25 index across all the docs

**Claude:** built `pipeline/search_index.py` (SQLite full-text search with bm25 ranking, `data/search.db`, 37,636 documents, 40 seconds, 607 MB, file names weighted 10 times body, incremental, refreshed by `scan.py`), a `/api/search` endpoint and a "Search" tab (phrases, OR, exclude, prefix, deal and type filters, snippets, preview). 9 tests in `pipeline/test_search.py` pass. A search for "reuters" returned 25 documents, matching the earlier count.

## 8. Highlighting and unaddressed consents

**You:** add highlighting to the document preview what is unaddressed consents

**Claude:** added highlighting to the preview. Word and PowerPoint pages get highlights drawn on the page images, with a banner that lists the pages with matches. Excel, email and text get marked text and a "jump to first" link. Checked on a Word file and a workbook from a "thomson reuters" search; PowerPoint, email and text files and page 1 of a Word file were not viewed, and no automated test covers it.

Explained that an unaddressed consent is a counterparty the graph says must approve the deal that is neither in the schedule's consent sections nor the subject of a consent request in the data room. For gaming that is 5: Granite Harbor Forensics LLC, Ostmark Engine Systems GmbH, Photon Grid Play, Inc., Praetorian Source Escrow, LLC and Yamato Interactive Corporation. Other deals (earlier counts): pharma 8, oil-gas 7, grocery 2, enterprise 9, media 15, cybersecurity 32, sports 28, restaurant 40, aerospace 4. Counts for cybersecurity, restaurant and sports are probably inflated by customer and franchise contracts (not checked). These are leads, not findings.

## 9. Save chat

**You:** save chat to file

**Claude:** wrote this file.

## Files made or changed in this part

- `plan_after1deal.md`, `1deal_results.md` (rerun numbers in the results tab data)
- `review-app/kg_schema.yaml`, `pipeline/kg.py`, `pipeline/test_kg.py`, `web/src/KGraph.jsx`, `web/src/Results.jsx`
- `review-app/pipeline/search_index.py`, `pipeline/test_search.py`, `web/src/Search.jsx`, `server.py`, `pipeline/scan.py`
- `review-app/README.md` (Search section and the question table)
