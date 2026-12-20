# Held-out score: document-comparison checks

Run `f8b00a536b2d`. Code unchanged since it was frozen (scoring/frozen.sha256), before the held-out criteria were opened for scoring.
Split and rule: scoring/split.json. The earlier checks matched no criteria on these six deals.

| Deal | Criteria | New leads | Leads matching | States | Same issue | Coverage |
|---|---|---|---|---|---|---|
| cybersecurity-tuck-in | 635 | 25 | 8 | 3 | 10 | 2.0% |
| gaming-strategic-acquisition | 608 | 16 | 7 | 5 | 8 | 2.1% |
| grocery-horizontal-merger | 686 | 18 | 3 | 1 | 4 | 0.7% |
| media-recap | 504 | 23 | 4 | 1 | 5 | 1.2% |
| oil-gas-horizontal-merger | 438 | 25 | 6 | 2 | 5 | 1.6% |
| sports-media-consolidation | 789 | 25 | 7 | 5 | 4 | 1.1% |
| **Total** | 3660 | 132 | 35 | 17 | 36 | 1.4% |

| Check | Leads | Matching |
|---|---|---|
| consent | 48 | 8 |
| expired | 7 | 2 |
| gap | 72 | 25 |
| omitted | 5 | 0 |

## Caveats

- Judged by hand by the author of the checks, from a keyword shortlist and searches by name.
- A few oil-gas and sports criteria had appeared in earlier shortlists, so those two deals are not perfectly unseen.
- Several counterparty names are extracted badly (for example 'Landlord, and Cottonwood Retail Operations, LLC').
- Do not tune the checks against these six deals and reuse this score.
