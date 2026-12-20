# Folder cluster summaries, for an agent

Every folder of the data room (628 of them) is clustered by the longest phrase its file names share; each cluster has a summary JSON.

    index.json                                         every deal, folder and cluster with the file to open
    clusters.jsonl                                     one line per cluster: id, deal, folder, phrase, size, headline, keywords (grep this first)
    <deal>/<folder>/summary.json                       the folder: its clusters, files that belong to none, the phrase all its files share
    <deal>/<folder>/summary_<phrase>.json              one cluster, e.g. summary_master-transfer-agreement.json

A cluster file has: `summary` (text written from the documents, not by a model), `similarities` (headings, sentences, companies and numbers in many of its
documents), `differences` (per document: what is only in it), `numbers` (dollar amounts, percentages, quantities, each with a link), `tables` (counts, the
largest tables with header, first rows and a link, layouts that repeat), `figures` (images, captions), `excel` (workbooks, sheets, formulas with status and a link,
documents the cells cite) and `members` (every file with its path). A `link` has `doc_id`, `line` or table index, a `preview` address (open it in the review app,
which highlights the phrase) and, for a sheet, `sheet_api`. A cluster with more than 8 files is also split into sub-clusters ("committee minutes" ->
"audit committee minutes", "compensation committee minutes"); the sub-cluster files name their `parent_cluster`.
How to search: grep `clusters.jsonl`, or use the review app: Summaries tab, or GET /api/summaries/search?q=... Regenerate: python3 pipeline/folder_clusters.py (in review-app).
Cautions: the clusters come from file names only; the numbers are the ones written as $, % or with a unit; tables are Word tables (workbook sheets are listed under `excel`).
