# Excel groups, for an agent

The data room's Excel workbooks (8,795) grouped by deal, company and year.

    index.json                     every deal, its file, its folder and its largest groups
    <deal>.json                    the whole deal in one file: `summary`, `involved_companies` (one line each, with `duplicates`), then every group with its workbooks' names, paths and sheet names
    company_index.json             a hashmap: company name (lower case, no legal suffix) -> the deals it is in, workbook and group counts, years, and the paths of that deal's file and group files
    <deal>/index.json              the groups of one deal (company, year, number of workbooks, file name)
    <deal>/<company>-<year>.json   one group: the workbooks in it

How to use it:
1. Read `index.json`, pick a deal. `<deal>.json` has all of its groups (one line each) with their workbooks; `<deal>/index.json` lists the groups, and each group's own file in `<deal>/` adds row counts, column headers and sheet links.
2. Open the group's JSON for detail. Each workbook has `path` (the .xlsx file), its `sheets` (name, rows, columns, column headers) and `sheet_links`
   (which sheet refers to which, by a formula or a Related Tab column; always inside the same workbook).
3. Choose the sheet from its name and headers, then open the .xlsx at `path` and read that sheet.

Duplicates: `duplicates.groups_in_this_deal` is how many groups (years) a company name is in within this deal; `duplicates.other_deals` lists the other deals that name it, with the path of each deal file. Look a company up in `company_index.json` with `jq '.companies["meridian studios"]'`. Names match exactly (after removing the legal suffix), so a different spelling is a different company, and a few names are not companies (a state, a regulator).

Cautions: the company is the one a workbook is most about, chosen by counting company names (weighted by rarity in the deal) or from the file
name; the year is the last 2015-2025 year in the file name, else the most common one in its dates. Both are heuristics. A group named
"Kestrel (group)" holds several companies that share a first word; `company_names_in_group` lists them. The review-data-room deal has only 2 workbooks.
Formulas are text inside cells (they are not live), and `formulas_that_differ` marks sheets whose written formula does not reproduce the number beside it,
often because the sheet holds only a sample of the rows. Regenerate with `python3 pipeline/export_clusters.py` in the review-app folder.
