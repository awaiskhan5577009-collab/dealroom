# Risk leads scored against the grading criteria

Run `8d8b49a90409`. Judge: Claude, by hand, shortlist by shared figures, IDs and names.

- **States**: the lead's own text would satisfy the criterion.
- **Same issue**: following the lead would reach the fact, but the lead does not state it.

| Deal | Criteria | Leads | States | Same issue | Coverage, both |
|---|---|---|---|---|---|
| aerospace-vertical-integration | 498 | 5 | 0 | 2 | 0.4% |
| cybersecurity-tuck-in | 635 | 1 | 0 | 0 | 0.0% |
| enterprise-software-diversification | 879 | 6 | 0 | 2 | 0.2% |
| gaming-strategic-acquisition | 608 | 0 | 0 | 0 | 0.0% |
| grocery-horizontal-merger | 686 | 4 | 0 | 0 | 0.0% |
| media-recap | 504 | 0 | 0 | 0 | 0.0% |
| oil-gas-horizontal-merger | 438 | 14 | 0 | 0 | 0.0% |
| pharma-pipeline-acquisition | 555 | 12 | 1 | 14 | 2.7% |
| rail-horizontal-merger | 1114 | 21 | 1 | 27 | 2.5% |
| restaurant-pe-buyout | 653 | 3 | 0 | 2 | 0.3% |
| review-data-room-red-flag-review | 50 | 1 | 0 | 0 | 0.0% |
| sports-media-consolidation | 789 | 3 | 0 | 0 | 0.0% |
| **Total** | 7409 | 70 | 2 | 47 | 0.7% |

## By check

| Check | Leads | Leads matching any criterion |
|---|---|---|
| accrual | 12 | 8 |
| conflict | 1 | 1 |
| duplicate | 5 | 0 |
| forecast | 1 | 1 |
| outlier | 17 | 0 |
| reserve | 30 | 13 |
| speaker | 4 | 4 |

## Caveats

- The builder of the checks also judged them. No independent or model grader was used.
- Candidates were shortlisted by shared figures, IDs and names, so a match worded differently can be missed.
- A criterion is one fact a written report must contain, so a list of leads scores low by construction.
- The criteria have now been read. Tuning the checks against them would make this score meaningless unless some deals are held out.
