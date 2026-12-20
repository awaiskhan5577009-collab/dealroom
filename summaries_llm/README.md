# Model summaries of clusters: instructions and cost estimate

Nothing here was sent to a model. `batches.jsonl` has one line per request of 20 clusters (instruction and context list). `instructions.jsonl` has one line per cluster: the instruction that would be sent, the documents that would go above it as context (ids, names, how many characters of each) and the estimated tokens, for three sizes of context. `instruction_template.md` is the instruction with its fields. `estimate.json` has the totals. Regenerate with `python3 pipeline/llm_summaries.py` in the review-app folder.
