# Plan after the first deal: smaller prompts, gated hops

Written 2026-12-14. Nothing in this plan has been run against a model. Figures marked "measured" come from the gaming deal on this machine; gate thresholds are proposals that still need calibrating.

## What was measured (gaming deal, 879 documents chosen for reading)

| Text | Characters | Note |
|---|---|---|
| Full text of those documents | 51.7M | measured |
| Sent by the first-deal run (header plus keyword paragraphs, 14k cap each) | 10.1M | measured |
| After removing repeated paragraphs | 10.0M | measured: almost no gain, so don't bother |
| Trigger paragraphs plus a 600-character header only | 1.9M | measured: 81% less input |
| Documents with any trigger phrase | 610 of 879 | measured |
| Documents with change-of-control wording | 148 of 879 | measured |

The 81% cut is **not** proven safe: it may drop facts. Test it at Gate 1 before trusting it.

**Output tokens drive the bill.** At V4.1 Flash prices ($0.106 in, $0.513 out per million) the estimate was about $0.31 of input and $0.56 of output in stage 1. So sending fewer documents and asking for fewer, shorter facts saves more than trimming input.

## Local tools to shrink prompts

| Tool | Use | On this machine |
|---|---|---|
| SQLite FTS5 | Find the passages for each question instead of sending whole documents | available |
| `rank_bm25` | Rank passages; send the top few per counterparty or matter | installed |
| `rg` and regular expressions | Trigger phrases, dates, amounts, case and licence numbers | installed |
| `compare_docs.py` (this app) | Consent, expiry, dispute and gap checks at no model cost; use its hits to choose what to read | built |
| `rapidfuzz` | Match party names across documents and the disclosure schedule; fixes the garbled names | installed |
| `spacy` | Extract organisations, dates and money (needs a language model download, not checked) | package installed |
| `sentence-transformers` | Local embeddings to find passages that use different wording (needs a model download) | package installed |
| `tokenizers` / `transformers` | Count tokens properly instead of characters divided by 3.6 (needs DeepSeek's tokenizer file) | installed |
| Ollama | A local model for first-pass filtering. It is still a model call, just not a paid one | installed, models not checked |

Not installed and only worth adding if needed: `gliner` (entities), `dateparser`, `llmlingua` (prompt compression; it can garble the clause wording and numbers these checks depend on).

## Gated multi-hop strategy

Each hop writes its inputs and outputs to `data/llm_runs/<deal>/hop<N>/`, so a failed gate costs nothing to revisit. A hop runs only if the previous gate passes **and** its estimated cost fits the remaining budget.

| Hop | What happens | Model cost |
|---|---|---|
| 0 | Local funnel: rules, search and schedule matching produce candidate passages | free |
| 1 | Flash reads a stratified sample of 100 documents, trigger passages only | about $0.15 |
| 2 | Flash reads the remaining candidate documents | about $0.50 |
| 3 | Local join of facts with the disclosure schedule produces candidate mismatches | free |
| 4 | Flash checks each candidate, given only the two passages in question | about $0.10 per 100 |
| 5 | V4 Pro reviews only material or uncertain items | about $0.40 per 20 |

These costs are rough estimates from list prices. Re-estimate from real token usage after each hop.

### Gates

Every gate is checked by code, not by asking a model whether its own answer is good. Change the extraction schema so each fact carries a **verbatim quote**; the run now in progress does not ask for one.

| Gate | Pass when | If it fails |
|---|---|---|
| **G0** before Hop 1 | Candidates exist, and the whole-run estimate is within budget | Tighten filters |
| **G1** before Hop 2 | On the sample: at least 98% of answers parse; at least 90% of quotes appear word for word in the source; trimmed input keeps at least 90% of the facts that fuller input finds (run 20 documents both ways); cost per document is within 1.3 times the estimate | Fix the prompt or filters and repeat the sample once; otherwise stop |
| **G2** before Hop 4 | Each candidate has a verified quote on **both** sides (or a documented absence after a local search) and a matched party name | Drop it |
| **G3** before Hop 5 | The item is confirmed or "unsure" **and** material: a consent, a licence or an amount above a set threshold | Keep the Flash result |
| **G4** before another deal | A person checked 30 random findings and at least half were worth raising; cost per useful finding is acceptable | Stop and rethink |

### Deciding whether to pay for the next call
Pay when: (chance the call changes the outcome) × (value of getting it right) is more than its cost. In practice:

- Track **new confirmed findings per dollar** for each hop.
- Stop a hop when the last 100 documents added fewer than 3 new confirmed findings.
- Set a hard cap per hop and per deal, and check it between chunks, as `llm_compare.py` already does.

## Calibration and scoring

- Calibrate thresholds by hand-labelling 30 facts and 30 findings from the first deal.
- Never use `task.json` criteria inside a gate. That would make the score meaningless.
- All 12 deals have now had their criteria read at least partly, so scores from here are **not** an independent test. For a fair one, use a new data room, or have someone else write the gates and prompts without seeing the criteria.

## Next build steps (no model calls needed)

1. Add the FTS5 and BM25 passage selector.
2. Add `quote` to the fact schema and a local quote checker.
3. Fix party-name matching with `rapidfuzz`.
4. Add per-hop estimates, caps and gate reports.
5. Ask for approval, then run Hop 1 only.
