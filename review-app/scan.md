# Data room scan results

Written 2026-12-14 from `data/docs.db`. Source: `/Users/dc/dealroom/dealroom_data/harvey-labs/tasks`.

**Do not rescan to answer questions about these documents.** Use this file, `scan/manifest.csv.gz` or `data/docs.db`.

## Reuse and reproduce

| File | Contents |
|---|---|
| `data/docs.db` | SQLite: `docs` (path, size, mtime, hashes, features, compressed full text, shingles, MinHash signature), `members` (cluster of each document at each level), `pages` |
| `scan/manifest.csv.gz` | One row per document: path, hashes, features, page count, cluster and similarity at all three levels. No document text |
| `cache/pdf/<id>.pdf` | Rendered Word and PowerPoint files |

- `python3 pipeline/scan.py` reuses the saved results and reads only new or changed files (by size and modification time).
- `python3 pipeline/cluster.py` rebuilds clusters from the saved signatures without opening any source file.
- `python3 pipeline/report.py` rewrites this file and the manifest.
- `python3 pipeline/scan.py --rescan` forces a full scan.

Method: text is lowercased and whitespace-collapsed. Identical text = exact duplicate. Otherwise similarity is the Jaccard overlap of 5-word phrases with the cluster's original (its longest document); candidates come from MinHash LSH, then the overlap is computed exactly. Clustering is per file type, across all deals. Levels: strict ≥80%, similar ≥50%, related ≥20%. Candidate search is approximate, so a few pairs near the 20% floor can be missed. Images and formatting are not compared.

## Inventory

| Type | Files | MB | Unreadable |
|---|---|---|---|
| Word | 23,910 | 1,640 | 0 |
| Excel | 8,795 | 241 | 0 |
| PowerPoint | 1,003 | 60 | 0 |
| Email | 3,060 | 20 | 0 |
| Text | 868 | 55 | 0 |

| Deal | Word | Excel | PowerPoint | Email | Text | Total |
|---|---|---|---|---|---|---|
| aerospace-vertical-integration | 1,708 | 661 | 85 | 369 | 40 | 2,863 |
| cybersecurity-tuck-in | 2,319 | 736 | 72 | 273 | 113 | 3,513 |
| enterprise-software-diversification | 2,402 | 826 | 130 | 144 | 131 | 3,633 |
| gaming-strategic-acquisition | 2,019 | 957 | 151 | 154 | 110 | 3,391 |
| grocery-horizontal-merger | 1,743 | 1,022 | 143 | 228 | 54 | 3,190 |
| media-recap | 1,289 | 893 | 40 | 280 | 98 | 2,600 |
| oil-gas-horizontal-merger | 1,730 | 1,186 | 156 | 618 | 91 | 3,781 |
| pharma-pipeline-acquisition | 2,640 | 745 | 41 | 336 | 96 | 3,858 |
| rail-horizontal-merger | 3,772 | 187 | 0 | 102 | 0 | 4,061 |
| restaurant-pe-buyout | 2,015 | 843 | 98 | 345 | 77 | 3,378 |
| review-data-room-red-flag-review | 11 | 2 | 0 | 0 | 0 | 13 |
| sports-media-consolidation | 2,262 | 737 | 87 | 211 | 58 | 3,355 |

## Length

| Type | Measure | Files | Min | Median | 90th pct | Max |
|---|---|---|---|---|---|---|
| Word | pages | 23,910 | 1 | 38 | 68 | 2876 |
| Word | words | 23,910 | 22 | 10706 | 18886 | 60805 |
| Excel | sheets | 8,795 | 1 | 11 | 16 | 36 |
| Excel | rows | 8,795 | 11 | 181 | 398 | 2872 |
| Excel | words | 8,795 | 105 | 5667 | 12741 | 33549 |
| PowerPoint | slides | 1,003 | 5 | 24 | 41 | 75 |
| PowerPoint | words | 1,003 | 376 | 1367 | 2480 | 4729 |
| Email | words | 3,060 | 87 | 673 | 1553 | 10444 |
| Text | words | 868 | 443 | 7343 | 12997 | 32740 |
| Text | lines | 868 | 58 | 565 | 1131 | 3270 |

## Clusters

| Level | Type | Clusters | With 2+ | Docs in those | Largest | Exact | Near | Similar | Related |
|---|---|---|---|---|---|---|---|---|---|
| strict | Word | 23,903 | 7 | 14 | 2 | 7 | 0 | 0 | 0 |
| strict | Excel | 8,791 | 4 | 8 | 2 | 4 | 0 | 0 | 0 |
| strict | PowerPoint | 1,003 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| strict | Email | 3,060 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| strict | Text | 868 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| similar | Word | 23,900 | 10 | 20 | 2 | 7 | 0 | 3 | 0 |
| similar | Excel | 8,789 | 6 | 12 | 2 | 4 | 0 | 2 | 0 |
| similar | PowerPoint | 1,003 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| similar | Email | 3,059 | 1 | 2 | 2 | 0 | 0 | 1 | 0 |
| similar | Text | 868 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| related | Word | 23,254 | 324 | 980 | 33 | 7 | 0 | 2 | 647 |
| related | Excel | 8,641 | 93 | 247 | 8 | 4 | 0 | 1 | 149 |
| related | PowerPoint | 992 | 6 | 17 | 5 | 0 | 0 | 0 | 11 |
| related | Email | 3,036 | 19 | 43 | 4 | 0 | 0 | 1 | 23 |
| related | Text | 855 | 5 | 18 | 8 | 0 | 0 | 0 | 13 |

## All duplicate and similar clusters (similar level)

### Word

- **#1** (2 docs)
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/prairie-2024-executive-confidentiality-and-invention-assignment-agreem.docx`
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/elias-k-warrenton-executive-confidentiality-and-invention-assignment-a.docx` — similar, 55%
- **#2** (2 docs)
  - `diligence/cybersecurity-tuck-in/documents/1.0 Corporate and Transaction/1.1 Organization and Subsidiaries/sentinel-cloud-india-private-limited-articles-of-association-004.docx`
  - `diligence/cybersecurity-tuck-in/documents/1.0 Corporate and Transaction/1.1 Organization and Subsidiaries/sentinel-cloud-india-private-limited-articles-of-association.docx` — exact, 100%
- **#3** (2 docs)
  - `diligence/cybersecurity-tuck-in/documents/1.0 Corporate and Transaction/1.1 Organization and Subsidiaries/sentinel-cloud-israel-ltd-articles-of-association-001.docx`
  - `diligence/cybersecurity-tuck-in/documents/1.0 Corporate and Transaction/1.1 Organization and Subsidiaries/sentinel-cloud-israel-ltd-articles-of-association.docx` — exact, 100%
- **#4** (2 docs)
  - `diligence/cybersecurity-tuck-in/documents/1.0 Corporate and Transaction/1.1 Organization and Subsidiaries/sentinel-cloud-uk-ltd-articles-of-association-002.docx`
  - `diligence/cybersecurity-tuck-in/documents/1.0 Corporate and Transaction/1.1 Organization and Subsidiaries/sentinel-cloud-uk-ltd-articles-of-association.docx` — exact, 100%
- **#5** (2 docs)
  - `diligence/cybersecurity-tuck-in/documents/1.0 Corporate and Transaction/1.5 Financings Investor Rights and Secondary Transfers/amended-and-restated-right-of-first-refusal-and-co-sale-agreement-seri-026.docx`
  - `diligence/cybersecurity-tuck-in/documents/1.0 Corporate and Transaction/1.5 Financings Investor Rights and Secondary Transfers/amended-and-restated-right-of-first-refusal-and-co-sale-agreement-seri.docx` — exact, 100%
- **#6** (2 docs)
  - `diligence/cybersecurity-tuck-in/documents/2.0 Financial Information/2.1 Audited Financial Statements and Accounting Records/sentinel-cloud-security-inc-audited-consolidated-financial-statements--003.docx`
  - `diligence/cybersecurity-tuck-in/documents/2.0 Financial Information/2.1 Audited Financial Statements and Accounting Records/sentinel-cloud-security-inc-audited-consolidated-financial-statements-.docx` — exact, 100%
- **#7** (2 docs)
  - `diligence/cybersecurity-tuck-in/documents/5.0 Product Technology and Intellectual Property/5.4 Product Architecture Releases and Deployment/sentinelgraph-developer-portal-setup-guide-008.docx`
  - `diligence/cybersecurity-tuck-in/documents/5.0 Product Technology and Intellectual Property/5.4 Product Architecture Releases and Deployment/sentinelgraph-developer-portal-setup-guide.docx` — exact, 100%
- **#8** (2 docs)
  - `diligence/cybersecurity-tuck-in/documents/8.0 Litigation and Disputes/8.2 PTAB and Patent Office Proceedings/sentinel-cloud-security-v-trident-security-technologies-notice-of-fili-004.docx`
  - `diligence/cybersecurity-tuck-in/documents/8.0 Litigation and Disputes/8.2 PTAB and Patent Office Proceedings/sentinel-cloud-security-v-trident-security-technologies-notice-of-fili.docx` — exact, 100%
- **#9** (2 docs)
  - `diligence/gaming-strategic-acquisition/documents/2.0 Corporate Organization and Governance/2.1 Charter Documents and Entity Structure/confetti-mobile-ltd-delaware-certificate-of-good-standing.docx`
  - `diligence/gaming-strategic-acquisition/documents/2.0 Corporate Organization and Governance/2.1 Charter Documents and Entity Structure/palisade-interactive-inc-delaware-certificate-of-good-standing.docx` — similar, 71%
- **#10** (2 docs)
  - `diligence/restaurant-pe-buyout/documents/7.0 Technology Data Privacy and Cybersecurity/7.4 Ad-Tech CRM SMS and Data-Sharing Contracts/boardwalk-uk-privacy-notice-and-cookie-statement-v2023-04.docx`
  - `diligence/restaurant-pe-buyout/documents/7.0 Technology Data Privacy and Cybersecurity/7.4 Ad-Tech CRM SMS and Data-Sharing Contracts/boardwalk-uk-privacy-notice-and-cookie-statement-v2022-07.docx` — similar, 53%

### Excel

- **#1** (2 docs)
  - `diligence/cybersecurity-tuck-in/documents/3.0 Tax/3.2 Indirect Tax VAT and GST/sentinel-cloud-uk-vat-return-and-reconciliation-period-ended-30-june-2-005.xlsx`
  - `diligence/cybersecurity-tuck-in/documents/3.0 Tax/3.2 Indirect Tax VAT and GST/sentinel-cloud-uk-vat-return-and-reconciliation-period-ended-30-june-2.xlsx` — exact, 100%
- **#2** (2 docs)
  - `diligence/cybersecurity-tuck-in/documents/3.0 Tax/3.2 Indirect Tax VAT and GST/sentinel-cloud-uk-vat-return-and-reconciliation-period-ended-30-septem-006.xlsx`
  - `diligence/cybersecurity-tuck-in/documents/3.0 Tax/3.2 Indirect Tax VAT and GST/sentinel-cloud-uk-vat-return-and-reconciliation-period-ended-30-septem.xlsx` — exact, 100%
- **#3** (2 docs)
  - `diligence/cybersecurity-tuck-in/documents/3.0 Tax/3.5 Payroll Tax and Statutory Remittances/sentinel-cloud-israel-ltd-pension-and-severance-remittance-register-cy-003.xlsx`
  - `diligence/cybersecurity-tuck-in/documents/3.0 Tax/3.5 Payroll Tax and Statutory Remittances/sentinel-cloud-israel-ltd-pension-and-severance-remittance-register-cy.xlsx` — exact, 100%
- **#4** (2 docs)
  - `diligence/cybersecurity-tuck-in/documents/3.0 Tax/3.5 Payroll Tax and Statutory Remittances/sentinel-cloud-security-u-s-federal-form-941-payroll-tax-return-packag-012.xlsx`
  - `diligence/cybersecurity-tuck-in/documents/3.0 Tax/3.5 Payroll Tax and Statutory Remittances/sentinel-cloud-security-u-s-federal-form-941-payroll-tax-return-packag.xlsx` — exact, 100%
- **#5** (2 docs)
  - `diligence/enterprise-software-diversification/documents/10.0 Litigation Claims and Disputes/10.4 Acquisition Earnout and Indemnity Claims/onyxguard-acquisition-escrow-balance-statement-march-2023.xlsx`
  - `diligence/enterprise-software-diversification/documents/10.0 Litigation Claims and Disputes/10.4 Acquisition Earnout and Indemnity Claims/onyxguard-acquisition-escrow-balance-statement-april-2023.xlsx` — similar, 52%
- **#6** (2 docs)
  - `diligence/pharma-pipeline-acquisition/documents/9.0 R&D Clinical and Regulatory/9.2 IND BLA NDA and Marketing Authorization Files/active-ind-bla-nda-register-regulatory-operations-current-snapshot-202.xlsx`
  - `diligence/pharma-pipeline-acquisition/documents/9.0 R&D Clinical and Regulatory/9.2 IND BLA NDA and Marketing Authorization Files/active-ind-bla-nda-register-signing-disclosure-snapshot-2023-03-12.xlsx` — similar, 63%

### Email

- **#1** (2 docs)
  - `diligence/oil-gas-horizontal-merger/documents/11.0 Litigation and Disputes/11.1 Corentyne-Ipomoea ROFR ICC Arbitration/2024-04-02-icc-secretariat-correspondence-respondents-co-arbitrator-di.eml`
  - `diligence/oil-gas-horizontal-merger/documents/11.0 Litigation and Disputes/11.1 Corentyne-Ipomoea ROFR ICC Arbitration/2024-03-29-icc-secretariat-correspondence-claimants-co-arbitrator-disc.eml` — similar, 52%

## 25 largest related clusters per type

### Word

- **#1** (33 docs)
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/jonas-becker-s450-barrel-tooling-inventions-agreement.docx`
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/aman-gupta-catia-automation-software-invention-agreement.docx` — related, 28%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/aisha-qureshi-autoclave-process-engineering-inventions-agreement.docx` — related, 28%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/tanya-k-markovic-government-programs-technical-data-agreement.docx` — related, 25%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/evan-r-dunbar-cmmc-systems-engineering-confidentiality-agreement.docx` — related, 27%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/ruth-e-martinez-nonconformance-systems-confidentiality-agreement.docx` — related, 27%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/troy-m-wallace-tulsa-production-liaison-agreement.docx` — related, 29%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/mei-lin-chen-digital-thread-software-confidentiality-and-inventions-ag.docx` — related, 29%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/maya-watanabe-990-program-engineering-inventions-agreement.docx` — related, 30%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/rafael-ortega-composite-repair-methods-invention-agreement.docx` — related, 30%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/eleanor-kim-export-controlled-technical-data-confidentiality-agreement.docx` — related, 27%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/marcus-b-landry-wichita-mrb-engineering-inventions-agreement.docx` — related, 29%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/owen-t-mcneill-renton-rework-support-invention-agreement.docx` — related, 31%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/ana-s-lef-vre-s450-digital-manufacturing-inventions-agreement.docx` — related, 22%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/grace-e-whitaker-wichita-building-4-rework-verification-agreement.docx` — related, 29%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/daniel-mercer-kinston-production-control-confidentiality-agreement.docx` — related, 29%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/anika-s-deshpande-pc-0704-manufacturing-engineering-invention-agreemen.docx` — related, 31%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/irene-a-baptiste-wichita-inspection-systems-invention-agreement.docx` — related, 30%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/martin-j-pike-wichita-quality-engineering-invention-agreement.docx` — related, 30%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/eloise-garnier-saint-nazaire-program-quality-agreement.docx` — related, 25%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/kendra-oakes-materials-lab-invention-agreement.docx` — related, 30%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/noah-voss-pr-eng-sec-plm-administrator-confidentiality-agreement.docx` — related, 29%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/selina-r-patel-mcalester-quality-engineering-agreement.docx` — related, 31%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/hannah-j-price-employee-confidentiality-and-inventions-agreement.docx` — related, 29%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/mikhail-sokolov-hypersonic-tooling-technical-data-agreement.docx` — related, 29%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/samuel-okafor-780-max-block-7-manufacturing-engineering-agreement.docx` — related, 32%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/prairie-2022-employee-confidentiality-inventions-non-competition-and-n.docx` — related, 33%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/lena-petrova-s250-wing-rework-engineering-agreement.docx` — related, 25%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/bethany-r-sloan-quality-escape-portal-software-inventions-agreement.docx` — related, 32%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/youssef-benkirane-casablanca-manufacturing-systems-agreement.docx` — related, 24%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/carlos-e-ramirez-windmill-mes-engineering-inventions-agreement.docx` — related, 32%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/leila-h-farouk-kinston-composite-process-invention-agreement.docx` — related, 33%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/fiona-macleod-belfast-site-quality-confidentiality-and-inventions-agre.docx` — related, 24%
- **#2** (28 docs)
  - `diligence/sports-media-consolidation/documents/2.0 Corporate Organization and Capitalization/2.2 Capitalization Stock Records and Equity Awards/samuel-price-2023-staff-rsu-award-notice.docx`
  - `diligence/sports-media-consolidation/documents/2.0 Corporate Organization and Capitalization/2.2 Capitalization Stock Records and Equity Awards/vivian-sato-2022-service-rsu-award-notice.docx` — related, 21%
  - `diligence/sports-media-consolidation/documents/2.0 Corporate Organization and Capitalization/2.2 Capitalization Stock Records and Equity Awards/celeste-park-2023-q1-service-rsu-award-notice.docx` — related, 21%
  - `diligence/sports-media-consolidation/documents/2.0 Corporate Organization and Capitalization/2.2 Capitalization Stock Records and Equity Awards/claire-donnelly-2022-service-rsu-award-notice.docx` — related, 23%
  - `diligence/sports-media-consolidation/documents/2.0 Corporate Organization and Capitalization/2.2 Capitalization Stock Records and Equity Awards/preston-locke-2021-service-rsu-award-notice.docx` — related, 22%
  - `diligence/sports-media-consolidation/documents/2.0 Corporate Organization and Capitalization/2.2 Capitalization Stock Records and Equity Awards/sofia-navarro-2022-service-rsu-award-notice.docx` — related, 23%
  - `diligence/sports-media-consolidation/documents/2.0 Corporate Organization and Capitalization/2.2 Capitalization Stock Records and Equity Awards/olivia-ng-2022-new-hire-rsu-award-notice.docx` — related, 24%
  - `diligence/sports-media-consolidation/documents/2.0 Corporate Organization and Capitalization/2.2 Capitalization Stock Records and Equity Awards/june-warwick-2023-staff-rsu-award-notice.docx` — related, 22%
  - `diligence/sports-media-consolidation/documents/2.0 Corporate Organization and Capitalization/2.2 Capitalization Stock Records and Equity Awards/lena-okafor-2023-q1-service-rsu-award-notice.docx` — related, 23%
  - `diligence/sports-media-consolidation/documents/2.0 Corporate Organization and Capitalization/2.2 Capitalization Stock Records and Equity Awards/nikhil-kadam-2022-annual-service-rsu-award-notice.docx` — related, 22%
  - `diligence/sports-media-consolidation/documents/2.0 Corporate Organization and Capitalization/2.2 Capitalization Stock Records and Equity Awards/owen-mercer-2023-q1-service-rsu-award-notice.docx` — related, 22%
  - `diligence/sports-media-consolidation/documents/2.0 Corporate Organization and Capitalization/2.2 Capitalization Stock Records and Equity Awards/preston-locke-2022-annual-service-rsu-award-notice.docx` — related, 22%
  - `diligence/sports-media-consolidation/documents/2.0 Corporate Organization and Capitalization/2.2 Capitalization Stock Records and Equity Awards/marisol-vega-2022-annual-service-rsu-award-notice.docx` — related, 21%
  - `diligence/sports-media-consolidation/documents/2.0 Corporate Organization and Capitalization/2.2 Capitalization Stock Records and Equity Awards/dev-patel-2023-staff-rsu-award-notice.docx` — related, 23%
  - `diligence/sports-media-consolidation/documents/2.0 Corporate Organization and Capitalization/2.2 Capitalization Stock Records and Equity Awards/avery-chen-2022-service-rsu-award-notice.docx` — related, 24%
  - `diligence/sports-media-consolidation/documents/2.0 Corporate Organization and Capitalization/2.2 Capitalization Stock Records and Equity Awards/daniel-mehta-2022-service-rsu-award-notice.docx` — related, 24%
  - `diligence/sports-media-consolidation/documents/2.0 Corporate Organization and Capitalization/2.2 Capitalization Stock Records and Equity Awards/keisha-morgan-2023-q1-service-rsu-award-notice.docx` — related, 24%
  - `diligence/sports-media-consolidation/documents/2.0 Corporate Organization and Capitalization/2.2 Capitalization Stock Records and Equity Awards/marisol-vega-2021-service-rsu-award-notice.docx` — related, 23%
  - `diligence/sports-media-consolidation/documents/2.0 Corporate Organization and Capitalization/2.2 Capitalization Stock Records and Equity Awards/peter-caldwell-2022-new-hire-rsu-award-notice.docx` — related, 24%
  - `diligence/sports-media-consolidation/documents/2.0 Corporate Organization and Capitalization/2.2 Capitalization Stock Records and Equity Awards/mia-alvarez-2023-new-hire-rsu-award-notice.docx` — related, 24%
  - `diligence/sports-media-consolidation/documents/2.0 Corporate Organization and Capitalization/2.2 Capitalization Stock Records and Equity Awards/danielle-cho-2022-annual-service-rsu-award-notice.docx` — related, 24%
  - `diligence/sports-media-consolidation/documents/2.0 Corporate Organization and Capitalization/2.2 Capitalization Stock Records and Equity Awards/lucas-bennett-2023-new-hire-rsu-award-notice.docx` — related, 22%
  - `diligence/sports-media-consolidation/documents/2.0 Corporate Organization and Capitalization/2.2 Capitalization Stock Records and Equity Awards/hannah-whitcombe-2023-staff-rsu-award-notice.docx` — related, 26%
  - `diligence/sports-media-consolidation/documents/2.0 Corporate Organization and Capitalization/2.2 Capitalization Stock Records and Equity Awards/maya-ibarra-2023-staff-rsu-award-notice.docx` — related, 24%
  - `diligence/sports-media-consolidation/documents/2.0 Corporate Organization and Capitalization/2.2 Capitalization Stock Records and Equity Awards/leon-bishop-2023-staff-rsu-award-notice.docx` — related, 23%
  - `diligence/sports-media-consolidation/documents/2.0 Corporate Organization and Capitalization/2.2 Capitalization Stock Records and Equity Awards/erin-malloy-2023-staff-rsu-award-notice.docx` — related, 25%
  - `diligence/sports-media-consolidation/documents/2.0 Corporate Organization and Capitalization/2.2 Capitalization Stock Records and Equity Awards/jordan-vale-2023-q1-service-rsu-award-notice.docx` — related, 28%
  - `diligence/sports-media-consolidation/documents/2.0 Corporate Organization and Capitalization/2.2 Capitalization Stock Records and Equity Awards/gabrielle-torres-2023-staff-rsu-award-notice.docx` — related, 26%
- **#3** (14 docs)
  - `diligence/pharma-pipeline-acquisition/documents/14.0 Litigation Investigations and Insurance/14.6 Stockholder and Merger-Related Litigation/indemnification-agreement-martin-q-devereaux.docx`
  - `diligence/pharma-pipeline-acquisition/documents/14.0 Litigation Investigations and Insurance/14.6 Stockholder and Merger-Related Litigation/indemnification-agreement-ines-grohmann.docx` — related, 21%
  - `diligence/pharma-pipeline-acquisition/documents/14.0 Litigation Investigations and Insurance/14.6 Stockholder and Merger-Related Litigation/indemnification-agreement-nadia-s-youssef.docx` — related, 20%
  - `diligence/pharma-pipeline-acquisition/documents/14.0 Litigation Investigations and Insurance/14.6 Stockholder and Merger-Related Litigation/indemnification-agreement-camille-r-ng.docx` — related, 23%
  - `diligence/pharma-pipeline-acquisition/documents/14.0 Litigation Investigations and Insurance/14.6 Stockholder and Merger-Related Litigation/indemnification-agreement-susanna-b-whitfield.docx` — related, 21%
  - `diligence/pharma-pipeline-acquisition/documents/14.0 Litigation Investigations and Insurance/14.6 Stockholder and Merger-Related Litigation/indemnification-agreement-toby-e-sinclair.docx` — related, 22%
  - `diligence/pharma-pipeline-acquisition/documents/14.0 Litigation Investigations and Insurance/14.6 Stockholder and Merger-Related Litigation/indemnification-agreement-elena-k-voss.docx` — related, 21%
  - `diligence/pharma-pipeline-acquisition/documents/14.0 Litigation Investigations and Insurance/14.6 Stockholder and Merger-Related Litigation/indemnification-agreement-daniel-r-ellsworth.docx` — related, 21%
  - `diligence/pharma-pipeline-acquisition/documents/14.0 Litigation Investigations and Insurance/14.6 Stockholder and Merger-Related Litigation/indemnification-agreement-craig-sedgwick.docx` — related, 22%
  - `diligence/pharma-pipeline-acquisition/documents/14.0 Litigation Investigations and Insurance/14.6 Stockholder and Merger-Related Litigation/form-officer-indemnification-agreement.docx` — related, 23%
  - `diligence/pharma-pipeline-acquisition/documents/14.0 Litigation Investigations and Insurance/14.6 Stockholder and Merger-Related Litigation/indemnification-agreement-grant-h-leighton.docx` — related, 22%
  - `diligence/pharma-pipeline-acquisition/documents/14.0 Litigation Investigations and Insurance/14.6 Stockholder and Merger-Related Litigation/indemnification-agreement-felix-j-baumberger.docx` — related, 21%
  - `diligence/pharma-pipeline-acquisition/documents/14.0 Litigation Investigations and Insurance/14.6 Stockholder and Merger-Related Litigation/indemnification-agreement-ronald-m-danforth.docx` — related, 21%
  - `diligence/pharma-pipeline-acquisition/documents/14.0 Litigation Investigations and Insurance/14.6 Stockholder and Merger-Related Litigation/indemnification-agreement-priya-ramesh.docx` — related, 22%
- **#4** (12 docs)
  - `diligence/pharma-pipeline-acquisition/documents/8.0 Intellectual Property/8.3 Employee Consultant and Contractor IP Agreements/theracode-software-contractor-inventions-assignment-herantib-her2-ihc-.docx`
  - `diligence/pharma-pipeline-acquisition/documents/8.0 Intellectual Property/8.3 Employee Consultant and Contractor IP Agreements/boreal-safety-science-contractor-inventions-assignment-pharmacovigilan.docx` — related, 25%
  - `diligence/pharma-pipeline-acquisition/documents/8.0 Intellectual Property/8.3 Employee Consultant and Contractor IP Agreements/asteria-bioinformatics-contractor-inventions-assignment-kestrellink-re.docx` — related, 28%
  - `diligence/pharma-pipeline-acquisition/documents/8.0 Intellectual Property/8.3 Employee Consultant and Contractor IP Agreements/quarry-lane-ip-services-contractor-inventions-assignment-patent-docket.docx` — related, 21%
  - `diligence/pharma-pipeline-acquisition/documents/8.0 Intellectual Property/8.3 Employee Consultant and Contractor IP Agreements/vantage-trial-analytics-contractor-inventions-assignment-ex-us-launch-.docx` — related, 25%
  - `diligence/pharma-pipeline-acquisition/documents/8.0 Intellectual Property/8.3 Employee Consultant and Contractor IP Agreements/fjord-regulatory-systems-contractor-inventions-assignment-eu-pharmacov.docx` — related, 22%
  - `diligence/pharma-pipeline-acquisition/documents/8.0 Intellectual Property/8.3 Employee Consultant and Contractor IP Agreements/cobalt-ridge-clinical-contractor-inventions-assignment-cerviax-clinica.docx` — related, 27%
  - `diligence/pharma-pipeline-acquisition/documents/8.0 Intellectual Property/8.3 Employee Consultant and Contractor IP Agreements/maya-h-calder-contractor-inventions-assignment-adc-linker-chemistry-su.docx` — related, 28%
  - `diligence/pharma-pipeline-acquisition/documents/8.0 Intellectual Property/8.3 Employee Consultant and Contractor IP Agreements/lena-ortiz-contractor-inventions-assignment-herantib-adjuvant-clinical.docx` — related, 28%
  - `diligence/pharma-pipeline-acquisition/documents/8.0 Intellectual Property/8.3 Employee Consultant and Contractor IP Agreements/owen-mckenna-contractor-inventions-assignment-kestrellink-security-eng.docx` — related, 21%
  - `diligence/pharma-pipeline-acquisition/documents/8.0 Intellectual Property/8.3 Employee Consultant and Contractor IP Agreements/nimbus-cmc-consulting-contractor-inventions-assignment-everett-process.docx` — related, 27%
  - `diligence/pharma-pipeline-acquisition/documents/8.0 Intellectual Property/8.3 Employee Consultant and Contractor IP Agreements/blue-oak-qa-consulting-contractor-inventions-assignment-bothell-qualit.docx` — related, 30%
- **#5** (12 docs)
  - `diligence/sports-media-consolidation/documents/10.0 Litigation Investigations and Disputes/10.5 Indemnification Legal Fees and Advancement/indemnification-agreement-fiona-hartley.docx`
  - `diligence/sports-media-consolidation/documents/10.0 Litigation Investigations and Disputes/10.5 Indemnification Legal Fees and Advancement/indemnification-agreement-graham-tinsley.docx` — related, 21%
  - `diligence/sports-media-consolidation/documents/10.0 Litigation Investigations and Disputes/10.5 Indemnification Legal Fees and Advancement/indemnification-agreement-harriet-sloan.docx` — related, 23%
  - `diligence/sports-media-consolidation/documents/10.0 Litigation Investigations and Disputes/10.5 Indemnification Legal Fees and Advancement/indemnification-agreement-eleanor-voss.docx` — related, 23%
  - `diligence/sports-media-consolidation/documents/10.0 Litigation Investigations and Disputes/10.5 Indemnification Legal Fees and Advancement/indemnification-agreement-lydia-k-park.docx` — related, 22%
  - `diligence/sports-media-consolidation/documents/10.0 Litigation Investigations and Disputes/10.5 Indemnification Legal Fees and Advancement/indemnification-agreement-leila-rahman.docx` — related, 22%
  - `diligence/sports-media-consolidation/documents/10.0 Litigation Investigations and Disputes/10.5 Indemnification Legal Fees and Advancement/indemnification-agreement-renee-albright.docx` — related, 24%
  - `diligence/sports-media-consolidation/documents/10.0 Litigation Investigations and Disputes/10.5 Indemnification Legal Fees and Advancement/indemnification-agreement-colleen-markham.docx` — related, 24%
  - `diligence/sports-media-consolidation/documents/10.0 Litigation Investigations and Disputes/10.5 Indemnification Legal Fees and Advancement/indemnification-agreement-miguel-arroyo.docx` — related, 24%
  - `diligence/sports-media-consolidation/documents/10.0 Litigation Investigations and Disputes/10.5 Indemnification Legal Fees and Advancement/indemnification-agreement-sofia-del-toro.docx` — related, 24%
  - `diligence/sports-media-consolidation/documents/10.0 Litigation Investigations and Disputes/10.5 Indemnification Legal Fees and Advancement/indemnification-agreement-brian-hsu.docx` — related, 24%
  - `diligence/sports-media-consolidation/documents/10.0 Litigation Investigations and Disputes/10.5 Indemnification Legal Fees and Advancement/indemnification-agreement-tessa-quinn.docx` — related, 24%
- **#6** (11 docs)
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/caleb-s-morrissey-composite-layup-automation-inventions-agreement.docx`
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/priya-nair-mcalester-nacelle-manufacturing-inventions-agreement.docx` — related, 30%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/aaron-j-kessler-tulsa-wing-engineering-invention-agreement.docx` — related, 30%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/victor-hsu-supplier-quality-engineering-inventions-agreement.docx` — related, 32%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/nadia-el-mansouri-casablanca-harness-engineering-confidentiality-agree.docx` — related, 27%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/gareth-p-llewellyn-belfast-s250-engineering-confidentiality-and-invent.docx` — related, 25%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/marta-kowalska-structural-analysis-invention-agreement.docx` — related, 28%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/derrick-l-holcomb-wichita-tooling-development-invention-agreement.docx` — related, 32%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/chloe-n-mcintyre-prestwick-990-leading-edge-inventions-agreement.docx` — related, 30%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/prairie-2018-employee-confidentiality-and-inventions-agreement-form.docx` — related, 34%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/sofia-m-alvarez-senior-composite-process-engineer-invention-agreement.docx` — related, 37%
- **#7** (11 docs)
  - `diligence/cybersecurity-tuck-in/documents/9.0 Employment and Benefits/9.2 Contractors and Consultants/executed-independent-contractor-agreement-sofia-ramirez-govcloud-accou.docx`
  - `diligence/cybersecurity-tuck-in/documents/9.0 Employment and Benefits/9.2 Contractors and Consultants/executed-independent-contractor-agreement-christopher-vale-fedramp-evi.docx` — related, 27%
  - `diligence/cybersecurity-tuck-in/documents/9.0 Employment and Benefits/9.2 Contractors and Consultants/executed-independent-contractor-agreement-lauren-price-customer-renewa.docx` — related, 21%
  - `diligence/cybersecurity-tuck-in/documents/9.0 Employment and Benefits/9.2 Contractors and Consultants/executed-independent-contractor-agreement-nadia-brooks-federal-technic.docx` — related, 24%
  - `diligence/cybersecurity-tuck-in/documents/9.0 Employment and Benefits/9.2 Contractors and Consultants/executed-independent-contractor-agreement-grace-o-neill-remote-support.docx` — related, 28%
  - `diligence/cybersecurity-tuck-in/documents/9.0 Employment and Benefits/9.2 Contractors and Consultants/executed-independent-contractor-agreement-vanessa-ortiz-data-platform-.docx` — related, 27%
  - `diligence/cybersecurity-tuck-in/documents/9.0 Employment and Benefits/9.2 Contractors and Consultants/executed-independent-contractor-agreement-rachel-stein-platform-reliab.docx` — related, 25%
  - `diligence/cybersecurity-tuck-in/documents/9.0 Employment and Benefits/9.2 Contractors and Consultants/executed-independent-contractor-agreement-noah-whitaker-remote-devops-.docx` — related, 23%
  - `diligence/cybersecurity-tuck-in/documents/9.0 Employment and Benefits/9.2 Contractors and Consultants/executed-independent-contractor-agreement-victor-huang-customer-succes.docx` — related, 25%
  - `diligence/cybersecurity-tuck-in/documents/9.0 Employment and Benefits/9.2 Contractors and Consultants/executed-independent-contractor-agreement-leo-hernandez-cloud-telemetr.docx` — related, 23%
  - `diligence/cybersecurity-tuck-in/documents/9.0 Employment and Benefits/9.2 Contractors and Consultants/executed-independent-contractor-agreement-owen-patel-data-science-tool.docx` — related, 21%
- **#8** (11 docs)
  - `diligence/enterprise-software-diversification/documents/6.0 Intellectual Property and Product Technology/6.5 Open Source Compliance and Release Artifacts/tessera-control-plane-3-4-7-eula-and-release-legal-notices.docx`
  - `diligence/enterprise-software-diversification/documents/6.0 Intellectual Property and Product Technology/6.5 Open Source Compliance and Release Artifacts/vnexus-enterprise-8-2-4-ga-eula-and-release-legal-notices.docx` — related, 27%
  - `diligence/enterprise-software-diversification/documents/6.0 Intellectual Property and Product Technology/6.5 Open Source Compliance and Release Artifacts/vnexus-enterprise-8-1-9-lts-eula-and-release-legal-notices.docx` — related, 33%
  - `diligence/enterprise-software-diversification/documents/6.0 Intellectual Property and Product Technology/6.5 Open Source Compliance and Release Artifacts/tessera-control-plane-4-2-0-eula-and-release-legal-notices.docx` — related, 25%
  - `diligence/enterprise-software-diversification/documents/6.0 Intellectual Property and Product Technology/6.5 Open Source Compliance and Release Artifacts/novavault-cloud-on-helios-connector-3-4-7-eula-and-release-legal-notic.docx` — related, 22%
  - `diligence/enterprise-software-diversification/documents/6.0 Intellectual Property and Product Technology/6.5 Open Source Compliance and Release Artifacts/novavault-cloud-on-atlascloud-connector-3-4-7-eula-and-release-legal-n.docx` — related, 22%
  - `diligence/enterprise-software-diversification/documents/6.0 Intellectual Property and Product Technology/6.5 Open Source Compliance and Release Artifacts/novavault-cloud-on-nimbus-connector-3-4-7-eula-and-release-legal-notic.docx` — related, 21%
  - `diligence/enterprise-software-diversification/documents/6.0 Intellectual Property and Product Technology/6.5 Open Source Compliance and Release Artifacts/meshfabric-5-5-8-lts-eula-and-release-legal-notices.docx` — related, 20%
  - `diligence/grocery-horizontal-merger/documents/7.0 Intellectual Property Technology and Data/7.2 Software Products Architecture and Open Source/cottonwood-in-store-digital-signage-player-gpl-lgpl-source-offer-and-n.docx` — related, 31%
  - `diligence/gaming-strategic-acquisition/documents/7.0 Intellectual Property and Technology/7.3 Open Source and Build Compliance/frontline-ops-meridian-line-pc-client-1-18-4-oss-notices-and-attributi.docx` — related, 21%
  - `diligence/sports-media-consolidation/documents/8.0 Intellectual Property and Technology/8.3 Software Open Source and Product Delivery/ironclad-vault-android-app-v5-0-app-terms-and-third-party-notices.docx` — related, 22%
- **#9** (10 docs)
  - `diligence/grocery-horizontal-merger/documents/5.0 Real Estate Environmental and Insurance/5.3 Insurance Policies and Claims/indemnification-agreement-naomi-e-pritchard.docx`
  - `diligence/grocery-horizontal-merger/documents/5.0 Real Estate Environmental and Insurance/5.3 Insurance Policies and Claims/indemnification-agreement-margo-l-stein.docx` — related, 22%
  - `diligence/grocery-horizontal-merger/documents/5.0 Real Estate Environmental and Insurance/5.3 Insurance Policies and Claims/indemnification-agreement-harold-beckman.docx` — related, 22%
  - `diligence/grocery-horizontal-merger/documents/5.0 Real Estate Environmental and Insurance/5.3 Insurance Policies and Claims/cottonwood-form-director-and-officer-indemnification-agreement-and-und.docx` — related, 23%
  - `diligence/grocery-horizontal-merger/documents/5.0 Real Estate Environmental and Insurance/5.3 Insurance Policies and Claims/indemnification-agreement-evan-j-cho.docx` — related, 23%
  - `diligence/grocery-horizontal-merger/documents/5.0 Real Estate Environmental and Insurance/5.3 Insurance Policies and Claims/indemnification-agreement-ranjit-bhatta.docx` — related, 23%
  - `diligence/grocery-horizontal-merger/documents/5.0 Real Estate Environmental and Insurance/5.3 Insurance Policies and Claims/indemnification-agreement-lowell-p-hartmann.docx` — related, 23%
  - `diligence/grocery-horizontal-merger/documents/5.0 Real Estate Environmental and Insurance/5.3 Insurance Policies and Claims/indemnification-agreement-lena-vaughn.docx` — related, 23%
  - `diligence/grocery-horizontal-merger/documents/5.0 Real Estate Environmental and Insurance/5.3 Insurance Policies and Claims/indemnification-agreement-cassidy-r-ironhold.docx` — related, 22%
  - `diligence/grocery-horizontal-merger/documents/5.0 Real Estate Environmental and Insurance/5.3 Insurance Policies and Claims/indemnification-agreement-frank-d-amaya.docx` — related, 23%
- **#10** (10 docs)
  - `diligence/restaurant-pe-buyout/documents/8.0 Intellectual Property/8.2 Patents Inventions and Open Source/bsc-technologies-employee-confidentiality-and-inventions-assignment-ag.docx`
  - `diligence/restaurant-pe-buyout/documents/8.0 Intellectual Property/8.2 Patents Inventions and Open Source/aisha-p-morgan-bsc-technologies-confidentiality-and-inventions-assignm.docx` — related, 23%
  - `diligence/restaurant-pe-buyout/documents/8.0 Intellectual Property/8.2 Patents Inventions and Open Source/grace-y-tan-bsc-technologies-confidentiality-and-inventions-assignment.docx` — related, 24%
  - `diligence/restaurant-pe-buyout/documents/8.0 Intellectual Property/8.2 Patents Inventions and Open Source/sofia-n-valez-bsc-technologies-confidentiality-and-inventions-assignme.docx` — related, 25%
  - `diligence/restaurant-pe-buyout/documents/8.0 Intellectual Property/8.2 Patents Inventions and Open Source/maya-h-calder-bsc-technologies-confidentiality-and-inventions-assignme.docx` — related, 23%
  - `diligence/restaurant-pe-buyout/documents/8.0 Intellectual Property/8.2 Patents Inventions and Open Source/noor-a-siddiqui-bsc-technologies-confidentiality-and-inventions-assign.docx` — related, 23%
  - `diligence/restaurant-pe-buyout/documents/8.0 Intellectual Property/8.2 Patents Inventions and Open Source/hannah-e-quist-bsc-technologies-confidentiality-and-inventions-assignm.docx` — related, 24%
  - `diligence/restaurant-pe-buyout/documents/8.0 Intellectual Property/8.2 Patents Inventions and Open Source/lena-k-forsyth-bsc-technologies-confidentiality-and-inventions-assignm.docx` — related, 23%
  - `diligence/restaurant-pe-buyout/documents/8.0 Intellectual Property/8.2 Patents Inventions and Open Source/jocelyn-p-harrow-bsc-technologies-confidentiality-and-inventions-assig.docx` — related, 25%
  - `diligence/restaurant-pe-buyout/documents/8.0 Intellectual Property/8.2 Patents Inventions and Open Source/daniel-k-osei-bsc-technologies-confidentiality-and-inventions-assignme.docx` — related, 26%
- **#11** (9 docs)
  - `diligence/cybersecurity-tuck-in/documents/5.0 Product Technology and Intellectual Property/5.2 IP Ownership Assignments and Repository Records/executed-us-employee-piia-marcus-chen.docx`
  - `diligence/cybersecurity-tuck-in/documents/5.0 Product Technology and Intellectual Property/5.2 IP Ownership Assignments and Repository Records/executed-us-employee-piia-allison-kim.docx` — related, 20%
  - `diligence/cybersecurity-tuck-in/documents/5.0 Product Technology and Intellectual Property/5.2 IP Ownership Assignments and Repository Records/us-employee-proprietary-information-and-inventions-assignment-agreemen.docx` — related, 21%
  - `diligence/cybersecurity-tuck-in/documents/5.0 Product Technology and Intellectual Property/5.2 IP Ownership Assignments and Repository Records/executed-us-employee-piia-kelsey-morgan.docx` — related, 22%
  - `diligence/cybersecurity-tuck-in/documents/5.0 Product Technology and Intellectual Property/5.2 IP Ownership Assignments and Repository Records/executed-us-employee-piia-omar-williams.docx` — related, 21%
  - `diligence/cybersecurity-tuck-in/documents/5.0 Product Technology and Intellectual Property/5.2 IP Ownership Assignments and Repository Records/executed-us-employee-piia-chloe-adams.docx` — related, 22%
  - `diligence/cybersecurity-tuck-in/documents/5.0 Product Technology and Intellectual Property/5.2 IP Ownership Assignments and Repository Records/executed-us-employee-piia-victor-alvarez.docx` — related, 22%
  - `diligence/cybersecurity-tuck-in/documents/5.0 Product Technology and Intellectual Property/5.2 IP Ownership Assignments and Repository Records/executed-us-employee-piia-ryan-o-neill.docx` — related, 22%
  - `diligence/cybersecurity-tuck-in/documents/5.0 Product Technology and Intellectual Property/5.2 IP Ownership Assignments and Repository Records/executed-us-employee-piia-nadia-patel.docx` — related, 22%
- **#12** (9 docs)
  - `diligence/cybersecurity-tuck-in/documents/9.0 Employment and Benefits/9.3 Restrictive Covenants Retention and HR Compliance/hannah-reed-contractor-proprietary-information-and-inventions-assignme.docx`
  - `diligence/cybersecurity-tuck-in/documents/9.0 Employment and Benefits/9.3 Restrictive Covenants Retention and HR Compliance/colin-price-contractor-proprietary-information-and-inventions-assignme.docx` — related, 29%
  - `diligence/cybersecurity-tuck-in/documents/9.0 Employment and Benefits/9.3 Restrictive Covenants Retention and HR Compliance/dana-whitaker-contractor-proprietary-information-and-inventions-assign.docx` — related, 28%
  - `diligence/cybersecurity-tuck-in/documents/9.0 Employment and Benefits/9.3 Restrictive Covenants Retention and HR Compliance/grace-liu-contractor-proprietary-information-and-inventions-assignment.docx` — related, 27%
  - `diligence/cybersecurity-tuck-in/documents/9.0 Employment and Benefits/9.3 Restrictive Covenants Retention and HR Compliance/us-piia-2023-individual-contractor-proprietary-information-and-inventi.docx` — related, 27%
  - `diligence/cybersecurity-tuck-in/documents/9.0 Employment and Benefits/9.3 Restrictive Covenants Retention and HR Compliance/peter-lawson-contractor-proprietary-information-and-inventions-assignm.docx` — related, 28%
  - `diligence/cybersecurity-tuck-in/documents/9.0 Employment and Benefits/9.3 Restrictive Covenants Retention and HR Compliance/arjun-mehta-contractor-proprietary-information-and-inventions-assignme.docx` — related, 28%
  - `diligence/cybersecurity-tuck-in/documents/9.0 Employment and Benefits/9.3 Restrictive Covenants Retention and HR Compliance/victor-morales-contractor-proprietary-information-and-inventions-assig.docx` — related, 31%
  - `diligence/cybersecurity-tuck-in/documents/9.0 Employment and Benefits/9.3 Restrictive Covenants Retention and HR Compliance/evelyn-hart-contractor-proprietary-information-and-inventions-assignme.docx` — related, 28%
- **#13** (8 docs)
  - `diligence/pharma-pipeline-acquisition/documents/14.0 Litigation Investigations and Insurance/14.7 Insurance Policies and Claims/2022-2023-products-liability-tower-tenth-excess-policy-altamira-re.docx`
  - `diligence/pharma-pipeline-acquisition/documents/14.0 Litigation Investigations and Insurance/14.7 Insurance Policies and Claims/2022-2023-products-liability-tower-sixth-excess-policy-severn-specialt.docx` — related, 30%
  - `diligence/pharma-pipeline-acquisition/documents/14.0 Litigation Investigations and Insurance/14.7 Insurance Policies and Claims/2022-2023-products-liability-tower-fourth-excess-policy-ironvale-casua.docx` — related, 26%
  - `diligence/pharma-pipeline-acquisition/documents/14.0 Litigation Investigations and Insurance/14.7 Insurance Policies and Claims/2022-2023-products-liability-tower-ninth-excess-policy-vantage-crest.docx` — related, 33%
  - `diligence/pharma-pipeline-acquisition/documents/14.0 Litigation Investigations and Insurance/14.7 Insurance Policies and Claims/2022-2023-products-liability-tower-seventh-excess-policy-alderwick-re.docx` — related, 35%
  - `diligence/pharma-pipeline-acquisition/documents/14.0 Litigation Investigations and Insurance/14.7 Insurance Policies and Claims/2022-2023-products-liability-tower-third-excess-policy-blue-fen.docx` — related, 27%
  - `diligence/pharma-pipeline-acquisition/documents/14.0 Litigation Investigations and Insurance/14.7 Insurance Policies and Claims/2022-2023-products-liability-tower-fifth-excess-policy-montauk-e-s.docx` — related, 31%
  - `diligence/pharma-pipeline-acquisition/documents/14.0 Litigation Investigations and Insurance/14.7 Insurance Policies and Claims/2022-2023-products-liability-tower-eighth-excess-policy-continental-bi.docx` — related, 32%
- **#14** (7 docs)
  - `diligence/aerospace-vertical-integration/documents/10.0 Employees Benefits and Labor/10.1 Workforce Census Agreements and Contingent Labor/olivia-price-dss-confidentiality-inventions-and-restrictive-covenant-a.docx`
  - `diligence/aerospace-vertical-integration/documents/10.0 Employees Benefits and Labor/10.1 Workforce Census Agreements and Contingent Labor/maxwell-turner-confidentiality-inventions-and-restrictive-covenant-agr.docx` — related, 21%
  - `diligence/aerospace-vertical-integration/documents/10.0 Employees Benefits and Labor/10.1 Workforce Census Agreements and Contingent Labor/everett-coleman-confidentiality-inventions-and-restrictive-covenant-ag.docx` — related, 20%
  - `diligence/aerospace-vertical-integration/documents/10.0 Employees Benefits and Labor/10.1 Workforce Census Agreements and Contingent Labor/kimberly-cho-dss-confidentiality-inventions-and-restrictive-covenant-a.docx` — related, 22%
  - `diligence/aerospace-vertical-integration/documents/10.0 Employees Benefits and Labor/10.1 Workforce Census Agreements and Contingent Labor/rashid-malik-confidentiality-inventions-and-restrictive-covenant-agree.docx` — related, 22%
  - `diligence/aerospace-vertical-integration/documents/10.0 Employees Benefits and Labor/10.1 Workforce Census Agreements and Contingent Labor/hannah-brooks-confidentiality-inventions-and-restrictive-covenant-agre.docx` — related, 22%
  - `diligence/aerospace-vertical-integration/documents/10.0 Employees Benefits and Labor/10.1 Workforce Census Agreements and Contingent Labor/miles-abernathy-confidentiality-inventions-and-restrictive-covenant-ag.docx` — related, 22%
- **#15** (7 docs)
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/james-h-mccord-executive-confidentiality-and-invention-assignment-agre.docx`
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/julia-s-feldkamp-executive-confidentiality-and-invention-assignment-ag.docx` — related, 33%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/renata-villalobos-executive-confidentiality-and-invention-assignment-a.docx` — related, 31%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/kevin-r-boudreau-executive-confidentiality-and-invention-assignment-ag.docx` — related, 30%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/sabine-a-ozdemir-executive-confidentiality-and-invention-assignment-ag.docx` — related, 35%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/prairie-2024-executive-confidentiality-and-invention-assignment-agreem.docx` — related, 37%
  - `diligence/aerospace-vertical-integration/documents/6.0 Intellectual Property Technology and Software/6.2 Inventions Assignments Trade Secrets and Technical Data/elias-k-warrenton-executive-confidentiality-and-invention-assignment-a.docx` — related, 38%
- **#16** (7 docs)
  - `diligence/oil-gas-horizontal-merger/documents/3.0 Capitalization Securities and Incentive Equity/3.4 Public Securities and Ownership Filings/northstar-index-advisors-llc-schedule-13g-2023-year-end-beneficial-own.docx`
  - `diligence/oil-gas-horizontal-merger/documents/3.0 Capitalization Securities and Incentive Equity/3.4 Public Securities and Ownership Filings/cascade-river-index-trust-schedule-13g-2023-year-end-beneficial-owners.docx` — related, 22%
  - `diligence/oil-gas-horizontal-merger/documents/3.0 Capitalization Securities and Incentive Equity/3.4 Public Securities and Ownership Filings/palisade-mesa-capital-management-llc-schedule-13g-2023-year-end-benefi.docx` — related, 20%
  - `diligence/oil-gas-horizontal-merger/documents/3.0 Capitalization Securities and Incentive Equity/3.4 Public Securities and Ownership Filings/wexford-creek-capital-management-lp-schedule-13g-2023-year-end-benefic.docx` — related, 22%
  - `diligence/oil-gas-horizontal-merger/documents/3.0 Capitalization Securities and Incentive Equity/3.4 Public Securities and Ownership Filings/granite-harbor-asset-management-llc-schedule-13g-2023-year-end-benefic.docx` — related, 24%
  - `diligence/oil-gas-horizontal-merger/documents/3.0 Capitalization Securities and Incentive Equity/3.4 Public Securities and Ownership Filings/dryden-state-employees-retirement-system-schedule-13g-2023-year-end-be.docx` — related, 24%
  - `diligence/oil-gas-horizontal-merger/documents/3.0 Capitalization Securities and Incentive Equity/3.4 Public Securities and Ownership Filings/harborside-global-investors-llc-schedule-13g-2023-year-end-beneficial-.docx` — related, 27%
- **#17** (6 docs)
  - `diligence/aerospace-vertical-integration/documents/10.0 Employees Benefits and Labor/10.1 Workforce Census Agreements and Contingent Labor/avery-chen-confidentiality-inventions-and-restrictive-covenant-agreeme.docx`
  - `diligence/aerospace-vertical-integration/documents/10.0 Employees Benefits and Labor/10.1 Workforce Census Agreements and Contingent Labor/tessa-nguyen-confidentiality-inventions-and-restrictive-covenant-agree.docx` — related, 21%
  - `diligence/aerospace-vertical-integration/documents/10.0 Employees Benefits and Labor/10.1 Workforce Census Agreements and Contingent Labor/yvonne-park-confidentiality-inventions-and-restrictive-covenant-agreem.docx` — related, 21%
  - `diligence/aerospace-vertical-integration/documents/10.0 Employees Benefits and Labor/10.1 Workforce Census Agreements and Contingent Labor/connor-yale-confidentiality-inventions-and-restrictive-covenant-agreem.docx` — related, 22%
  - `diligence/aerospace-vertical-integration/documents/10.0 Employees Benefits and Labor/10.1 Workforce Census Agreements and Contingent Labor/martin-devereux-renton-support-confidentiality-inventions-and-restrict.docx` — related, 22%
  - `diligence/aerospace-vertical-integration/documents/10.0 Employees Benefits and Labor/10.1 Workforce Census Agreements and Contingent Labor/sofia-calderon-confidentiality-inventions-and-restrictive-covenant-agr.docx` — related, 21%
- **#18** (6 docs)
  - `diligence/cybersecurity-tuck-in/documents/5.0 Product Technology and Intellectual Property/5.2 IP Ownership Assignments and Repository Records/executed-us-contractor-piia-rina-sato.docx`
  - `diligence/cybersecurity-tuck-in/documents/5.0 Product Technology and Intellectual Property/5.2 IP Ownership Assignments and Repository Records/executed-us-contractor-piia-michelle-torres.docx` — related, 21%
  - `diligence/cybersecurity-tuck-in/documents/5.0 Product Technology and Intellectual Property/5.2 IP Ownership Assignments and Repository Records/executed-us-contractor-piia-peter-novak.docx` — related, 23%
  - `diligence/cybersecurity-tuck-in/documents/5.0 Product Technology and Intellectual Property/5.2 IP Ownership Assignments and Repository Records/executed-us-contractor-piia-samir-haddad.docx` — related, 25%
  - `diligence/cybersecurity-tuck-in/documents/5.0 Product Technology and Intellectual Property/5.2 IP Ownership Assignments and Repository Records/executed-us-contractor-piia-lena-brooks.docx` — related, 23%
  - `diligence/cybersecurity-tuck-in/documents/5.0 Product Technology and Intellectual Property/5.2 IP Ownership Assignments and Repository Records/executed-us-contractor-piia-thomas-greene.docx` — related, 24%
- **#19** (6 docs)
  - `diligence/cybersecurity-tuck-in/documents/9.0 Employment and Benefits/9.3 Restrictive Covenants Retention and HR Compliance/us-piia-2024-executive-officer-proprietary-information-and-inventions-.docx`
  - `diligence/cybersecurity-tuck-in/documents/9.0 Employment and Benefits/9.3 Restrictive Covenants Retention and HR Compliance/daniel-cho-proprietary-information-and-inventions-assignment-agreement.docx` — related, 24%
  - `diligence/cybersecurity-tuck-in/documents/9.0 Employment and Benefits/9.3 Restrictive Covenants Retention and HR Compliance/ethan-blake-proprietary-information-and-inventions-assignment-agreemen.docx` — related, 23%
  - `diligence/cybersecurity-tuck-in/documents/9.0 Employment and Benefits/9.3 Restrictive Covenants Retention and HR Compliance/avner-dagan-proprietary-information-and-inventions-assignment-agreemen.docx` — related, 25%
  - `diligence/cybersecurity-tuck-in/documents/9.0 Employment and Benefits/9.3 Restrictive Covenants Retention and HR Compliance/priya-natarajan-proprietary-information-and-inventions-assignment-agre.docx` — related, 23%
  - `diligence/cybersecurity-tuck-in/documents/9.0 Employment and Benefits/9.3 Restrictive Covenants Retention and HR Compliance/miriam-lasky-proprietary-information-and-inventions-assignment-agreeme.docx` — related, 24%
- **#20** (6 docs)
  - `diligence/enterprise-software-diversification/documents/8.0 Employees Benefits and Retention/8.3 Executive Employment and Retention/juliette-marchand-executive-employment-agreement.docx`
  - `diligence/enterprise-software-diversification/documents/8.0 Employees Benefits and Retention/8.3 Executive Employment and Retention/claire-ogawa-executive-employment-agreement.docx` — related, 20%
  - `diligence/enterprise-software-diversification/documents/8.0 Employees Benefits and Retention/8.3 Executive Employment and Retention/caroline-ibarra-executive-employment-agreement.docx` — related, 23%
  - `diligence/enterprise-software-diversification/documents/8.0 Employees Benefits and Retention/8.3 Executive Employment and Retention/anand-menon-executive-employment-agreement.docx` — related, 20%
  - `diligence/enterprise-software-diversification/documents/8.0 Employees Benefits and Retention/8.3 Executive Employment and Retention/lena-markovic-executive-employment-agreement.docx` — related, 22%
  - `diligence/enterprise-software-diversification/documents/8.0 Employees Benefits and Retention/8.3 Executive Employment and Retention/evan-sorensen-executive-employment-agreement.docx` — related, 22%
- **#21** (6 docs)
  - `diligence/media-recap/documents/8.0 Employment Labor and Benefits/8.1 Workforce Employment and Retention/edward-lau-retention-award-term-sheet.docx`
  - `diligence/media-recap/documents/8.0 Employment Labor and Benefits/8.1 Workforce Employment and Retention/siobhan-archer-retention-award-term-sheet.docx` — related, 20%
  - `diligence/media-recap/documents/8.0 Employment Labor and Benefits/8.1 Workforce Employment and Retention/sofia-reyes-retention-award-term-sheet.docx` — related, 22%
  - `diligence/media-recap/documents/8.0 Employment Labor and Benefits/8.1 Workforce Employment and Retention/helena-pierce-retention-award-term-sheet.docx` — related, 23%
  - `diligence/media-recap/documents/8.0 Employment Labor and Benefits/8.1 Workforce Employment and Retention/form-retention-award-term-sheet-key-employee.docx` — related, 22%
  - `diligence/media-recap/documents/8.0 Employment Labor and Benefits/8.1 Workforce Employment and Retention/tessa-whitaker-retention-award-term-sheet.docx` — related, 21%
- **#22** (6 docs)
  - `diligence/restaurant-pe-buyout/documents/8.0 Intellectual Property/8.2 Patents Inventions and Open Source/rachel-b-nordin-confidentiality-and-invention-assignment-agreement.docx`
  - `diligence/restaurant-pe-buyout/documents/8.0 Intellectual Property/8.2 Patents Inventions and Open Source/beatrice-a-holm-confidentiality-and-invention-assignment-agreement.docx` — related, 22%
  - `diligence/restaurant-pe-buyout/documents/8.0 Intellectual Property/8.2 Patents Inventions and Open Source/elena-v-ortiz-marin-confidentiality-and-invention-assignment-agreement.docx` — related, 20%
  - `diligence/restaurant-pe-buyout/documents/8.0 Intellectual Property/8.2 Patents Inventions and Open Source/monica-l-ruiz-confidentiality-and-invention-assignment-agreement.docx` — related, 24%
  - `diligence/restaurant-pe-buyout/documents/8.0 Intellectual Property/8.2 Patents Inventions and Open Source/owen-m-keane-confidentiality-and-invention-assignment-agreement.docx` — related, 23%
  - `diligence/restaurant-pe-buyout/documents/8.0 Intellectual Property/8.2 Patents Inventions and Open Source/neha-p-iyer-confidentiality-and-invention-assignment-agreement.docx` — related, 23%
- **#23** (6 docs)
  - `diligence/sports-media-consolidation/documents/12.0 Insurance and Risk Management/12.1 Insurance Policies and Claims/ironclad-wrestling-enterprises-2023-fourth-excess-d-o-liability-policy.docx`
  - `diligence/sports-media-consolidation/documents/12.0 Insurance and Risk Management/12.1 Insurance Policies and Claims/ironclad-wrestling-enterprises-2023-seventh-excess-d-o-liability-polic.docx` — related, 31%
  - `diligence/sports-media-consolidation/documents/12.0 Insurance and Risk Management/12.1 Insurance Policies and Claims/ironclad-wrestling-enterprises-2023-second-excess-d-o-liability-policy.docx` — related, 25%
  - `diligence/sports-media-consolidation/documents/12.0 Insurance and Risk Management/12.1 Insurance Policies and Claims/ironclad-wrestling-enterprises-2023-third-excess-d-o-liability-policy-.docx` — related, 25%
  - `diligence/sports-media-consolidation/documents/12.0 Insurance and Risk Management/12.1 Insurance Policies and Claims/ironclad-wrestling-enterprises-2023-sixth-excess-d-o-liability-policy-.docx` — related, 30%
  - `diligence/sports-media-consolidation/documents/12.0 Insurance and Risk Management/12.1 Insurance Policies and Claims/ironclad-wrestling-enterprises-2023-fifth-excess-d-o-liability-policy-.docx` — related, 31%
- **#24** (6 docs)
  - `diligence/sports-media-consolidation/documents/7.0 Human Capital Talent and Compensation/7.3 Talent Booking Development and Rights/development-contract-andre-baptiste-baptiste-blue.docx`
  - `diligence/sports-media-consolidation/documents/7.0 Human Capital Talent and Compensation/7.3 Talent Booking Development and Rights/development-contract-noah-kim-noah-knox.docx` — related, 22%
  - `diligence/sports-media-consolidation/documents/7.0 Human Capital Talent and Compensation/7.3 Talent Booking Development and Rights/development-contract-sofia-alvarez-sofia-sol.docx` — related, 20%
  - `diligence/sports-media-consolidation/documents/7.0 Human Capital Talent and Compensation/7.3 Talent Booking Development and Rights/development-contract-savannah-ellis-savvy-ellis.docx` — related, 21%
  - `diligence/sports-media-consolidation/documents/7.0 Human Capital Talent and Compensation/7.3 Talent Booking Development and Rights/development-contract-malcolm-reed-reed-maddox.docx` — related, 23%
  - `diligence/sports-media-consolidation/documents/7.0 Human Capital Talent and Compensation/7.3 Talent Booking Development and Rights/development-contract-felix-hart-hartbreaker.docx` — related, 22%
- **#25** (5 docs)
  - `diligence/aerospace-vertical-integration/documents/12.0 Litigation Investigations and Insurance/12.3 Insurance Policies Notices and Loss Runs/prairie-aerostructures-aviation-products-liability-policy-2023-2024-se.docx`
  - `diligence/aerospace-vertical-integration/documents/12.0 Litigation Investigations and Insurance/12.3 Insurance Policies Notices and Loss Runs/prairie-aerostructures-aviation-products-liability-policy-2024-2025-se.docx` — related, 39%
  - `diligence/aerospace-vertical-integration/documents/12.0 Litigation Investigations and Insurance/12.3 Insurance Policies Notices and Loss Runs/prairie-aerostructures-aviation-products-liability-policy-2023-2024-fi.docx` — related, 23%
  - `diligence/aerospace-vertical-integration/documents/12.0 Litigation Investigations and Insurance/12.3 Insurance Policies Notices and Loss Runs/prairie-aerostructures-aviation-products-liability-policy-2022-2023-se.docx` — related, 26%
  - `diligence/aerospace-vertical-integration/documents/12.0 Litigation Investigations and Insurance/12.3 Insurance Policies Notices and Loss Runs/prairie-aerostructures-aviation-products-liability-policy-2024-2025-fi.docx` — related, 23%

### Excel

- **#1** (8 docs)
  - `diligence/gaming-strategic-acquisition/documents/4.0 Financial Information/4.5 Treasury Cash and Debt-Like Items/july-2023-consolidated-treasury-cash-and-restricted-cash-schedule.xlsx`
  - `diligence/gaming-strategic-acquisition/documents/4.0 Financial Information/4.5 Treasury Cash and Debt-Like Items/august-22-2023-preliminary-consolidated-cash-snapshot.xlsx` — related, 26%
  - `diligence/gaming-strategic-acquisition/documents/4.0 Financial Information/4.5 Treasury Cash and Debt-Like Items/june-2023-consolidated-treasury-cash-and-restricted-cash-schedule.xlsx` — related, 40%
  - `diligence/gaming-strategic-acquisition/documents/4.0 Financial Information/4.5 Treasury Cash and Debt-Like Items/march-2023-consolidated-treasury-cash-and-restricted-cash-schedule.xlsx` — related, 36%
  - `diligence/gaming-strategic-acquisition/documents/4.0 Financial Information/4.5 Treasury Cash and Debt-Like Items/february-2023-consolidated-treasury-cash-and-restricted-cash-schedule.xlsx` — related, 36%
  - `diligence/gaming-strategic-acquisition/documents/4.0 Financial Information/4.5 Treasury Cash and Debt-Like Items/april-2023-consolidated-treasury-cash-and-restricted-cash-schedule.xlsx` — related, 37%
  - `diligence/gaming-strategic-acquisition/documents/4.0 Financial Information/4.5 Treasury Cash and Debt-Like Items/may-2023-consolidated-treasury-cash-and-restricted-cash-schedule.xlsx` — related, 38%
  - `diligence/gaming-strategic-acquisition/documents/4.0 Financial Information/4.5 Treasury Cash and Debt-Like Items/january-2023-consolidated-treasury-cash-and-restricted-cash-schedule.xlsx` — related, 29%
- **#2** (8 docs)
  - `diligence/oil-gas-horizontal-merger/documents/7.0 Hydrocarbon Assets and Operations/7.1 Reserves Acreage and Production/kestrel-december-2023-production-by-asset.xlsx`
  - `diligence/oil-gas-horizontal-merger/documents/7.0 Hydrocarbon Assets and Operations/7.1 Reserves Acreage and Production/kestrel-november-2023-production-by-asset.xlsx` — related, 26%
  - `diligence/oil-gas-horizontal-merger/documents/7.0 Hydrocarbon Assets and Operations/7.1 Reserves Acreage and Production/kestrel-september-2023-production-by-asset.xlsx` — related, 23%
  - `diligence/oil-gas-horizontal-merger/documents/7.0 Hydrocarbon Assets and Operations/7.1 Reserves Acreage and Production/kestrel-october-2023-production-by-asset.xlsx` — related, 24%
  - `diligence/oil-gas-horizontal-merger/documents/7.0 Hydrocarbon Assets and Operations/7.1 Reserves Acreage and Production/kestrel-august-2023-production-by-asset.xlsx` — related, 23%
  - `diligence/oil-gas-horizontal-merger/documents/7.0 Hydrocarbon Assets and Operations/7.1 Reserves Acreage and Production/kestrel-july-2023-production-by-asset.xlsx` — related, 22%
  - `diligence/oil-gas-horizontal-merger/documents/7.0 Hydrocarbon Assets and Operations/7.1 Reserves Acreage and Production/kestrel-june-2023-production-by-asset.xlsx` — related, 21%
  - `diligence/oil-gas-horizontal-merger/documents/7.0 Hydrocarbon Assets and Operations/7.1 Reserves Acreage and Production/kestrel-may-2023-production-by-asset.xlsx` — related, 21%
- **#3** (7 docs)
  - `diligence/enterprise-software-diversification/documents/2.0 Capitalization and Equity/2.1 Cap Table and Shareholder Records/nvlt-common-stock-ledger-report-vdr-opening-2023-06-20.xlsx`
  - `diligence/enterprise-software-diversification/documents/2.0 Capitalization and Equity/2.1 Cap Table and Shareholder Records/nvlt-common-stock-ledger-report-vdr-refresh-2023-06-15.xlsx` — related, 43%
  - `diligence/enterprise-software-diversification/documents/2.0 Capitalization and Equity/2.1 Cap Table and Shareholder Records/nvlt-common-stock-ledger-report-appraisal-record-snapshot-2023-06-14.xlsx` — related, 31%
  - `diligence/enterprise-software-diversification/documents/2.0 Capitalization and Equity/2.1 Cap Table and Shareholder Records/nvlt-common-stock-ledger-report-quarter-end-2023-03-31.xlsx` — related, 26%
  - `diligence/enterprise-software-diversification/documents/2.0 Capitalization and Equity/2.1 Cap Table and Shareholder Records/nvlt-common-stock-ledger-report-fiscal-year-end-2023-01-28.xlsx` — related, 27%
  - `diligence/enterprise-software-diversification/documents/2.0 Capitalization and Equity/2.1 Cap Table and Shareholder Records/nvlt-common-stock-ledger-report-monthly-2023-05-31.xlsx` — related, 27%
  - `diligence/enterprise-software-diversification/documents/2.0 Capitalization and Equity/2.1 Cap Table and Shareholder Records/nvlt-common-stock-ledger-report-monthly-2023-04-30.xlsx` — related, 27%
- **#4** (7 docs)
  - `diligence/oil-gas-horizontal-merger/documents/6.0 Debt Treasury Hedging and Insurance/6.1 Credit Facilities Notes and Liquidity/aldergate-rbl-borrowing-base-certificate-january-2024.xlsx`
  - `diligence/oil-gas-horizontal-merger/documents/6.0 Debt Treasury Hedging and Insurance/6.1 Credit Facilities Notes and Liquidity/aldergate-rbl-borrowing-base-certificate-march-2024.xlsx` — related, 26%
  - `diligence/oil-gas-horizontal-merger/documents/6.0 Debt Treasury Hedging and Insurance/6.1 Credit Facilities Notes and Liquidity/aldergate-rbl-borrowing-base-certificate-february-2024.xlsx` — related, 31%
  - `diligence/oil-gas-horizontal-merger/documents/6.0 Debt Treasury Hedging and Insurance/6.1 Credit Facilities Notes and Liquidity/aldergate-rbl-borrowing-base-certificate-q4-2023.xlsx` — related, 30%
  - `diligence/oil-gas-horizontal-merger/documents/6.0 Debt Treasury Hedging and Insurance/6.1 Credit Facilities Notes and Liquidity/aldergate-rbl-borrowing-base-certificate-q2-2023.xlsx` — related, 25%
  - `diligence/oil-gas-horizontal-merger/documents/6.0 Debt Treasury Hedging and Insurance/6.1 Credit Facilities Notes and Liquidity/aldergate-rbl-borrowing-base-certificate-q3-2023.xlsx` — related, 25%
  - `diligence/oil-gas-horizontal-merger/documents/6.0 Debt Treasury Hedging and Insurance/6.1 Credit Facilities Notes and Liquidity/aldergate-rbl-borrowing-base-certificate-q1-2023.xlsx` — related, 20%
- **#5** (6 docs)
  - `diligence/enterprise-software-diversification/documents/2.0 Capitalization and Equity/2.1 Cap Table and Shareholder Records/nvlt-common-stock-ledger-report-monthly-2022-04-30.xlsx`
  - `diligence/enterprise-software-diversification/documents/2.0 Capitalization and Equity/2.1 Cap Table and Shareholder Records/nvlt-common-stock-ledger-report-pre-signing-reconciliation-2022-05-20.xlsx` — related, 35%
  - `diligence/enterprise-software-diversification/documents/2.0 Capitalization and Equity/2.1 Cap Table and Shareholder Records/nvlt-common-stock-ledger-report-year-end-2021-12-31.xlsx` — related, 25%
  - `diligence/enterprise-software-diversification/documents/2.0 Capitalization and Equity/2.1 Cap Table and Shareholder Records/nvlt-common-stock-ledger-report-quarter-end-2022-03-31.xlsx` — related, 37%
  - `diligence/enterprise-software-diversification/documents/2.0 Capitalization and Equity/2.1 Cap Table and Shareholder Records/nvlt-common-stock-ledger-report-monthly-2022-01-31.xlsx` — related, 30%
  - `diligence/enterprise-software-diversification/documents/2.0 Capitalization and Equity/2.1 Cap Table and Shareholder Records/nvlt-common-stock-ledger-report-monthly-2022-02-28.xlsx` — related, 34%
- **#6** (5 docs)
  - `diligence/enterprise-software-diversification/documents/9.0 Real Estate Facilities and Environmental/9.3 Facilities Access Work Orders and Occupancy/harbourworks-serviced-offices-barangaroo-base-workspace-invoice-mar-20.xlsx`
  - `diligence/enterprise-software-diversification/documents/9.0 Real Estate Facilities and Environmental/9.3 Facilities Access Work Orders and Occupancy/harbourworks-serviced-offices-barangaroo-base-workspace-invoice-may-20.xlsx` — related, 42%
  - `diligence/enterprise-software-diversification/documents/9.0 Real Estate Facilities and Environmental/9.3 Facilities Access Work Orders and Occupancy/harbourworks-serviced-offices-barangaroo-base-workspace-invoice-feb-20.xlsx` — related, 38%
  - `diligence/enterprise-software-diversification/documents/9.0 Real Estate Facilities and Environmental/9.3 Facilities Access Work Orders and Occupancy/harbourworks-serviced-offices-barangaroo-base-workspace-invoice-jan-20.xlsx` — related, 39%
  - `diligence/enterprise-software-diversification/documents/9.0 Real Estate Facilities and Environmental/9.3 Facilities Access Work Orders and Occupancy/harbourworks-serviced-offices-barangaroo-base-workspace-invoice-jun-20.xlsx` — related, 38%
- **#7** (5 docs)
  - `diligence/oil-gas-horizontal-merger/documents/7.0 Hydrocarbon Assets and Operations/7.3 Ptarmigan and Balfour Operations/balfour-gas-plant-throughput-and-processing-report-november-2023.xlsx`
  - `diligence/oil-gas-horizontal-merger/documents/7.0 Hydrocarbon Assets and Operations/7.3 Ptarmigan and Balfour Operations/balfour-gas-plant-throughput-and-processing-report-july-2023.xlsx` — related, 24%
  - `diligence/oil-gas-horizontal-merger/documents/7.0 Hydrocarbon Assets and Operations/7.3 Ptarmigan and Balfour Operations/balfour-gas-plant-throughput-and-processing-report-september-2023.xlsx` — related, 25%
  - `diligence/oil-gas-horizontal-merger/documents/7.0 Hydrocarbon Assets and Operations/7.3 Ptarmigan and Balfour Operations/balfour-gas-plant-throughput-and-processing-report-june-2023.xlsx` — related, 23%
  - `diligence/oil-gas-horizontal-merger/documents/7.0 Hydrocarbon Assets and Operations/7.3 Ptarmigan and Balfour Operations/balfour-gas-plant-throughput-and-processing-report-may-2023.xlsx` — related, 20%
- **#8** (5 docs)
  - `diligence/pharma-pipeline-acquisition/documents/4.0 Finance and Reporting/4.4 Inventory COGS Accruals and Payables/kestrel-clinical-operations-accrual-workbook-june-2023-close.xlsx`
  - `diligence/pharma-pipeline-acquisition/documents/4.0 Finance and Reporting/4.4 Inventory COGS Accruals and Payables/kestrel-clinical-operations-accrual-workbook-may-2023-close.xlsx` — related, 26%
  - `diligence/pharma-pipeline-acquisition/documents/4.0 Finance and Reporting/4.4 Inventory COGS Accruals and Payables/kestrel-clinical-operations-accrual-workbook-april-2023-close.xlsx` — related, 23%
  - `diligence/pharma-pipeline-acquisition/documents/4.0 Finance and Reporting/4.4 Inventory COGS Accruals and Payables/kestrel-clinical-operations-accrual-workbook-february-2023-close.xlsx` — related, 23%
  - `diligence/pharma-pipeline-acquisition/documents/4.0 Finance and Reporting/4.4 Inventory COGS Accruals and Payables/kestrel-clinical-operations-accrual-workbook-march-2023-close.xlsx` — related, 22%
- **#9** (4 docs)
  - `diligence/aerospace-vertical-integration/documents/11.0 Privacy Cybersecurity and IT/11.2 Systems Access Retention and Data Flows/prairie-public-website-cookie-scan-report-2024-q2.xlsx`
  - `diligence/aerospace-vertical-integration/documents/11.0 Privacy Cybersecurity and IT/11.2 Systems Access Retention and Data Flows/prairie-public-website-cookie-scan-report-2024-q1.xlsx` — related, 33%
  - `diligence/aerospace-vertical-integration/documents/11.0 Privacy Cybersecurity and IT/11.2 Systems Access Retention and Data Flows/prairie-public-website-cookie-scan-report-2023-q4.xlsx` — related, 25%
  - `diligence/aerospace-vertical-integration/documents/11.0 Privacy Cybersecurity and IT/11.2 Systems Access Retention and Data Flows/prairie-public-website-cookie-scan-report-2023-q3.xlsx` — related, 21%
- **#10** (4 docs)
  - `diligence/enterprise-software-diversification/documents/10.0 Litigation Claims and Disputes/10.4 Acquisition Earnout and Indemnity Claims/onyxguard-acquisition-escrow-balance-statement-may-2023.xlsx`
  - `diligence/enterprise-software-diversification/documents/10.0 Litigation Claims and Disputes/10.4 Acquisition Earnout and Indemnity Claims/onyxguard-acquisition-escrow-balance-statement-march-2023.xlsx` — related, 28%
  - `diligence/enterprise-software-diversification/documents/10.0 Litigation Claims and Disputes/10.4 Acquisition Earnout and Indemnity Claims/onyxguard-acquisition-escrow-balance-statement-april-2023.xlsx` — related, 33%
  - `diligence/enterprise-software-diversification/documents/10.0 Litigation Claims and Disputes/10.4 Acquisition Earnout and Indemnity Claims/onyxguard-acquisition-escrow-balance-statement-february-2023.xlsx` — related, 27%
- **#11** (4 docs)
  - `diligence/pharma-pipeline-acquisition/documents/2.0 Corporate and Subsidiaries/2.4 Acquisitions Reorganizations and Historic Investments/cascadia-contingent-consideration-valuation-schedule-june-30-2023.xlsx`
  - `diligence/pharma-pipeline-acquisition/documents/2.0 Corporate and Subsidiaries/2.4 Acquisitions Reorganizations and Historic Investments/cascadia-contingent-consideration-valuation-schedule-december-31-2022.xlsx` — related, 31%
  - `diligence/pharma-pipeline-acquisition/documents/2.0 Corporate and Subsidiaries/2.4 Acquisitions Reorganizations and Historic Investments/cascadia-contingent-consideration-valuation-schedule-december-31-2021.xlsx` — related, 27%
  - `diligence/pharma-pipeline-acquisition/documents/2.0 Corporate and Subsidiaries/2.4 Acquisitions Reorganizations and Historic Investments/cascadia-contingent-consideration-valuation-schedule-december-31-2020.xlsx` — related, 23%
- **#12** (4 docs)
  - `diligence/sports-media-consolidation/documents/4.0 Financial Statements and Accounting/4.2 Management Reporting Forecasts and Deal Models/iwe-monthly-management-accounts-february-2023.xlsx`
  - `diligence/sports-media-consolidation/documents/4.0 Financial Statements and Accounting/4.2 Management Reporting Forecasts and Deal Models/iwe-monthly-management-accounts-june-2023.xlsx` — related, 22%
  - `diligence/sports-media-consolidation/documents/4.0 Financial Statements and Accounting/4.2 Management Reporting Forecasts and Deal Models/iwe-monthly-management-accounts-march-2023.xlsx` — related, 24%
  - `diligence/sports-media-consolidation/documents/4.0 Financial Statements and Accounting/4.2 Management Reporting Forecasts and Deal Models/iwe-monthly-management-accounts-april-2023.xlsx` — related, 25%
- **#13** (3 docs)
  - `diligence/cybersecurity-tuck-in/documents/6.0 Data Privacy Security and Compliance/6.2 DPAs BAAs Subprocessors and Data Transfers/sentinel-uk-crm-and-hr-processing-records-march-april-2025-update.xlsx`
  - `diligence/cybersecurity-tuck-in/documents/6.0 Data Privacy Security and Compliance/6.2 DPAs BAAs Subprocessors and Data Transfers/sentinel-uk-crm-and-hr-processing-records-january-february-2025-update.xlsx` — related, 24%
  - `diligence/cybersecurity-tuck-in/documents/6.0 Data Privacy Security and Compliance/6.1 Privacy Program and Policies/sentinel-cloud-uk-ropa-crm-customer-administration-and-hr-processing-r.xlsx` — related, 25%
- **#14** (3 docs)
  - `diligence/gaming-strategic-acquisition/documents/8.0 Products Live Operations and Monetization/8.1 Live-Ops Metrics and Product Planning/fy2022-console-platform-settlement-close-kirin-and-yamato.xlsx`
  - `diligence/gaming-strategic-acquisition/documents/4.0 Financial Information/4.3 Revenue Bookings and Deferred Revenue/console-platform-settlement-concentration-workpaper-fy2022-kirin-and-y.xlsx` — related, 25%
  - `diligence/gaming-strategic-acquisition/documents/4.0 Financial Information/4.3 Revenue Bookings and Deferred Revenue/fy2022-annual-settlement-statements-kirin-and-yamato-console-platforms.xlsx` — related, 29%
- **#15** (3 docs)
  - `diligence/media-recap/documents/3.0 Capitalization Securities and Equity Awards/3.1 Capitalization and Stock Records/2014-equity-incentive-plan-reserve-report-august-2024-diligence-extrac.xlsx`
  - `diligence/media-recap/documents/3.0 Capitalization Securities and Equity Awards/3.1 Capitalization and Stock Records/2014-equity-incentive-plan-reserve-report-q2-2024-close.xlsx` — related, 31%
  - `diligence/media-recap/documents/3.0 Capitalization Securities and Equity Awards/3.1 Capitalization and Stock Records/2014-equity-incentive-plan-reserve-report-june-grant-availability-snap.xlsx` — related, 21%
- **#16** (3 docs)
  - `diligence/media-recap/documents/6.0 Commercial Contracts and Revenue Relationships/6.4 Talent and Overall Deals/talent-and-overall-deals-ap-aging-august-15-2024-interim.xlsx`
  - `diligence/media-recap/documents/6.0 Commercial Contracts and Revenue Relationships/6.4 Talent and Overall Deals/talent-and-overall-deals-ap-aging-vdr-opening-august-22-2024.xlsx` — related, 23%
  - `diligence/media-recap/documents/6.0 Commercial Contracts and Revenue Relationships/6.4 Talent and Overall Deals/talent-and-overall-deals-ap-aging-july-2024-month-end.xlsx` — related, 24%
- **#17** (3 docs)
  - `diligence/media-recap/documents/9.0 Regulatory Filings and Government Inquiries/9.3 Broadcast Station Compliance/mbn-fcc-station-license-and-facility-schedule-southeast-and-central-as.xlsx`
  - `diligence/media-recap/documents/9.0 Regulatory Filings and Government Inquiries/9.3 Broadcast Station Compliance/mbn-fcc-station-license-and-facility-schedule-northeast-and-midwest-as.xlsx` — related, 38%
  - `diligence/media-recap/documents/9.0 Regulatory Filings and Government Inquiries/9.3 Broadcast Station Compliance/mbn-fcc-station-license-and-facility-schedule-northwest-mountain-and-u.xlsx` — related, 36%
- **#18** (3 docs)
  - `diligence/oil-gas-horizontal-merger/documents/10.0 Environmental HSE and Legacy Liabilities/10.3 Bramford UST and Retail Environmental Files/bramford-retail-environmental-reserve-rollforward-fy2023-year-end.xlsx`
  - `diligence/oil-gas-horizontal-merger/documents/10.0 Environmental HSE and Legacy Liabilities/10.3 Bramford UST and Retail Environmental Files/bramford-retail-environmental-reserve-rollforward-may-2024-vdr-update.xlsx` — related, 20%
  - `diligence/oil-gas-horizontal-merger/documents/10.0 Environmental HSE and Legacy Liabilities/10.3 Bramford UST and Retail Environmental Files/bramford-retained-environmental-reserve-rollforward-q1-2024.xlsx` — related, 21%
- **#19** (3 docs)
  - `diligence/oil-gas-horizontal-merger/documents/10.0 Environmental HSE and Legacy Liabilities/10.4 CERCLA Terminal Sites/cercla-terminal-sites-reserve-detail-february-2024-allocation-update.xlsx`
  - `diligence/oil-gas-horizontal-merger/documents/10.0 Environmental HSE and Legacy Liabilities/10.4 CERCLA Terminal Sites/cercla-terminal-sites-reserve-detail-2023-year-end-close.xlsx` — related, 43%
  - `diligence/oil-gas-horizontal-merger/documents/10.0 Environmental HSE and Legacy Liabilities/10.4 CERCLA Terminal Sites/cercla-terminal-sites-reserve-detail-2023-q3-close.xlsx` — related, 22%
- **#20** (3 docs)
  - `diligence/oil-gas-horizontal-merger/documents/15.0 Human Capital Benefits and Labor/15.4 Benefit Plans and Welfare Programs/kestrel-401-k-savings-plan-2022-adp-acp-coverage-and-top-heavy-testing.xlsx`
  - `diligence/oil-gas-horizontal-merger/documents/15.0 Human Capital Benefits and Labor/15.4 Benefit Plans and Welfare Programs/kestrel-401-k-savings-plan-2023-adp-acp-coverage-and-top-heavy-testing.xlsx` — related, 32%
  - `diligence/oil-gas-horizontal-merger/documents/15.0 Human Capital Benefits and Labor/15.4 Benefit Plans and Welfare Programs/kestrel-401-k-savings-plan-2021-adp-acp-coverage-and-top-heavy-testing.xlsx` — related, 28%
- **#21** (3 docs)
  - `diligence/oil-gas-horizontal-merger/documents/3.0 Capitalization Securities and Incentive Equity/3.2 Equity Plans Award Forms and Stock Administration/kestrel-2021-ltip-share-reserve-reconciliation-q2-2023.xlsx`
  - `diligence/oil-gas-horizontal-merger/documents/3.0 Capitalization Securities and Incentive Equity/3.2 Equity Plans Award Forms and Stock Administration/kestrel-2021-ltip-share-reserve-reconciliation-q3-2023.xlsx` — related, 22%
  - `diligence/oil-gas-horizontal-merger/documents/3.0 Capitalization Securities and Incentive Equity/3.2 Equity Plans Award Forms and Stock Administration/kestrel-2021-ltip-share-reserve-reconciliation-q1-2023.xlsx` — related, 23%
- **#22** (3 docs)
  - `diligence/oil-gas-horizontal-merger/documents/5.0 Tax/5.2 Tax Provision Attributes and Ownership Change/fy2023-state-nol-and-credit-carryforward-schedule-asc-740-support.xlsx`
  - `diligence/oil-gas-horizontal-merger/documents/5.0 Tax/5.2 Tax Provision Attributes and Ownership Change/q1-2024-state-nol-and-credit-carryforward-rollforward.xlsx` — related, 25%
  - `diligence/oil-gas-horizontal-merger/documents/5.0 Tax/5.2 Tax Provision Attributes and Ownership Change/fy2022-state-nol-and-credit-carryforward-schedule-final-provision.xlsx` — related, 27%
- **#23** (3 docs)
  - `diligence/oil-gas-horizontal-merger/documents/5.0 Tax/5.2 Tax Provision Attributes and Ownership Change/kestrel-federal-nol-and-credit-carryforward-schedule-fy2023-provision.xlsx`
  - `diligence/oil-gas-horizontal-merger/documents/5.0 Tax/5.2 Tax Provision Attributes and Ownership Change/kestrel-federal-nol-and-credit-carryforward-schedule-fy2022-provision.xlsx` — related, 32%
  - `diligence/oil-gas-horizontal-merger/documents/5.0 Tax/5.2 Tax Provision Attributes and Ownership Change/kestrel-federal-nol-and-credit-carryforward-schedule-fy2021-provision.xlsx` — related, 27%
- **#24** (3 docs)
  - `diligence/oil-gas-horizontal-merger/documents/5.0 Tax/5.5 Indirect Tax Withholding and Payroll Tax/fy2023-federal-and-multi-state-payroll-tax-accrual-workpaper.xlsx`
  - `diligence/oil-gas-horizontal-merger/documents/5.0 Tax/5.5 Indirect Tax Withholding and Payroll Tax/fy2021-federal-and-multi-state-payroll-tax-accrual-workpaper.xlsx` — related, 22%
  - `diligence/oil-gas-horizontal-merger/documents/5.0 Tax/5.5 Indirect Tax Withholding and Payroll Tax/fy2022-federal-and-multi-state-payroll-tax-accrual-workpaper.xlsx` — related, 24%
- **#25** (3 docs)
  - `diligence/oil-gas-horizontal-merger/documents/5.0 Tax/5.5 Indirect Tax Withholding and Payroll Tax/fy2023-north-dakota-payroll-tax-accrual-workpaper-ptarmigan-field-and-.xlsx`
  - `diligence/oil-gas-horizontal-merger/documents/5.0 Tax/5.5 Indirect Tax Withholding and Payroll Tax/fy2022-north-dakota-payroll-tax-accrual-workpaper-ptarmigan-field-and-.xlsx` — related, 32%
  - `diligence/oil-gas-horizontal-merger/documents/5.0 Tax/5.5 Indirect Tax Withholding and Payroll Tax/fy2021-north-dakota-payroll-tax-accrual-workpaper-ptarmigan-field-and-.xlsx` — related, 26%

### PowerPoint

- **#1** (5 docs)
  - `diligence/enterprise-software-diversification/documents/6.0 Intellectual Property and Product Technology/6.2 Trademarks and Brand Materials/fy2023-global-product-marketing-deck-master-template.pptx`
  - `diligence/enterprise-software-diversification/documents/6.0 Intellectual Property and Product Technology/6.2 Trademarks and Brand Materials/healthcare-and-life-sciences-cloud-operations-deck.pptx` — related, 30%
  - `diligence/enterprise-software-diversification/documents/6.0 Intellectual Property and Product Technology/6.2 Trademarks and Brand Materials/telecom-and-service-provider-network-cloud-deck.pptx` — related, 20%
  - `diligence/enterprise-software-diversification/documents/6.0 Intellectual Property and Product Technology/6.2 Trademarks and Brand Materials/enterprise-virtualization-for-financial-services.pptx` — related, 23%
  - `diligence/enterprise-software-diversification/documents/6.0 Intellectual Property and Product Technology/6.2 Trademarks and Brand Materials/japan-enterprise-product-showcase.pptx` — related, 20%
- **#2** (3 docs)
  - `diligence/enterprise-software-diversification/documents/6.0 Intellectual Property and Product Technology/6.2 Trademarks and Brand Materials/benelux-enterprise-cloud-portfolio-deck.pptx`
  - `diligence/enterprise-software-diversification/documents/6.0 Intellectual Property and Product Technology/6.2 Trademarks and Brand Materials/singapore-regional-product-briefing.pptx` — related, 23%
  - `diligence/enterprise-software-diversification/documents/6.0 Intellectual Property and Product Technology/6.2 Trademarks and Brand Materials/australia-and-new-zealand-customer-product-deck.pptx` — related, 21%
- **#3** (3 docs)
  - `diligence/enterprise-software-diversification/documents/6.0 Intellectual Property and Product Technology/6.2 Trademarks and Brand Materials/emea-strategic-accounts-portfolio-deck.pptx`
  - `diligence/enterprise-software-diversification/documents/6.0 Intellectual Property and Product Technology/6.2 Trademarks and Brand Materials/apac-strategic-accounts-portfolio-deck.pptx` — related, 21%
  - `diligence/enterprise-software-diversification/documents/6.0 Intellectual Property and Product Technology/6.2 Trademarks and Brand Materials/dach-product-portfolio-customer-deck.pptx` — related, 21%
- **#4** (2 docs)
  - `diligence/media-recap/documents/2.0 Transaction Documents and Signing Records/2.3 Advisor Engagements and Deal Process Materials/special-committee-revised-proposal-and-class-consideration-review-june.pptx`
  - `diligence/media-recap/documents/2.0 Transaction Documents and Signing Records/2.3 Advisor Engagements and Deal Process Materials/special-committee-preliminary-halcyon-indication-review-may-31-2024.pptx` — related, 20%
- **#5** (2 docs)
  - `diligence/oil-gas-horizontal-merger/documents/2.0 Corporate Organization and Governance/2.2 Kestrel Board and Committee Minute Books/april-2024-corentyne-ipomoea-settlement-discussion-materials.pptx`
  - `diligence/oil-gas-horizontal-merger/documents/2.0 Corporate Organization and Governance/2.2 Kestrel Board and Committee Minute Books/may-6-2024-special-board-materials-claimant-term-sheet-review.pptx` — related, 23%
- **#6** (2 docs)
  - `diligence/restaurant-pe-buyout/documents/11.0 Human Capital Benefits and Compensation/11.3 Wage-Hour Classification and Contractor Records/fwh-field-development-organization-chart-may-2023-ceo-transition-updat.pptx`
  - `diligence/restaurant-pe-buyout/documents/11.0 Human Capital Benefits and Compensation/11.3 Wage-Hour Classification and Contractor Records/fwh-field-development-organization-chart-january-2023.pptx` — related, 29%

### Email

- **#1** (4 docs)
  - `diligence/oil-gas-horizontal-merger/documents/11.0 Litigation and Disputes/11.3 Halbrook Corvallis and Commercial Disputes/clerk-notice-case-assignment-and-summons-returned-executed-halbrook-oc.eml`
  - `diligence/oil-gas-horizontal-merger/documents/11.0 Litigation and Disputes/11.3 Halbrook Corvallis and Commercial Disputes/nef-38-answer-and-counterclaims-kestrel-operating.eml` — related, 23%
  - `diligence/oil-gas-horizontal-merger/documents/11.0 Litigation and Disputes/11.3 Halbrook Corvallis and Commercial Disputes/nef-1-complaint-halbrook-ocean-drilling-ltd-v-kestrel-e-p-operating-ll.eml` — related, 21%
  - `diligence/oil-gas-horizontal-merger/documents/11.0 Litigation and Disputes/11.3 Halbrook Corvallis and Commercial Disputes/nef-31-first-amended-complaint-halbrook-ocean-trailblazer-contract.eml` — related, 22%
- **#2** (4 docs)
  - `diligence/oil-gas-horizontal-merger/documents/11.0 Litigation and Disputes/11.3 Halbrook Corvallis and Commercial Disputes/docket-entry-96-order-on-partial-summary-judgment.eml`
  - `diligence/oil-gas-horizontal-merger/documents/11.0 Litigation and Disputes/11.3 Halbrook Corvallis and Commercial Disputes/nef-81-halbrook-reply-in-support-of-partial-summary-judgment.eml` — related, 28%
  - `diligence/oil-gas-horizontal-merger/documents/11.0 Litigation and Disputes/11.3 Halbrook Corvallis and Commercial Disputes/nef-74-kestrel-opposition-to-partial-summary-judgment.eml` — related, 28%
  - `diligence/oil-gas-horizontal-merger/documents/11.0 Litigation and Disputes/11.3 Halbrook Corvallis and Commercial Disputes/nef-62-halbrook-motion-for-partial-summary-judgment.eml` — related, 25%
- **#3** (3 docs)
  - `diligence/oil-gas-horizontal-merger/documents/11.0 Litigation and Disputes/11.2 Securities and Stockholder Litigation/wexler-v-meridian-sdny-case-assignment-notice-2024-03-15.eml`
  - `diligence/oil-gas-horizontal-merger/documents/11.0 Litigation and Disputes/11.2 Securities and Stockholder Litigation/wexler-v-meridian-initial-pretrial-conference-order-ecf-notice-2024-03.eml` — related, 27%
  - `diligence/oil-gas-horizontal-merger/documents/11.0 Litigation and Disputes/11.2 Securities and Stockholder Litigation/wexler-v-meridian-ecf-notice-of-complaint-and-civil-cover-sheet-2024-0.eml` — related, 23%
- **#4** (2 docs)
  - `diligence/aerospace-vertical-integration/documents/12.0 Litigation Investigations and Insurance/12.1 Litigation Docket Pleadings and Demands/2024-06-18-selat-aviation-consent-response-prairie-selat-jv-interest.eml`
  - `diligence/aerospace-vertical-integration/documents/5.0 Commercial Contracts and Claims/5.5 Joint Venture and Program Partner Records/selat-aviation-transfer-reservation-notice-2024-06-18.eml` — related, 32%
- **#5** (2 docs)
  - `diligence/cybersecurity-tuck-in/documents/1.0 Corporate and Transaction/1.6 Prior Acquisitions and Strategic Transactions/cobaltgraph-integration-milestone-notice-january-2025.eml`
  - `diligence/cybersecurity-tuck-in/documents/1.0 Corporate and Transaction/1.6 Prior Acquisitions and Strategic Transactions/cobaltgraph-arr-milestone-notice-november-2024.eml` — related, 22%
- **#6** (2 docs)
  - `diligence/cybersecurity-tuck-in/documents/10.0 Real Estate and Facilities/10.4 Estoppels Landlord Consents and Default Notices/embarcadero-tower-waiver-and-acknowledgement-follow-up-535-mission-str.eml`
  - `diligence/cybersecurity-tuck-in/documents/10.0 Real Estate and Facilities/10.4 Estoppels Landlord Consents and Default Notices/embarcadero-tower-permitted-transfer-notice-and-landlord-response-535-.eml` — related, 21%
- **#7** (2 docs)
  - `diligence/cybersecurity-tuck-in/documents/4.0 Commercial Contracts/4.2 Customer Notices Account Correspondence and Tenders/fy25-top-account-billing-and-renewal-correspondence-digest-march-2025.eml`
  - `diligence/cybersecurity-tuck-in/documents/4.0 Commercial Contracts/4.2 Customer Notices Account Correspondence and Tenders/fy25-top-account-retention-notices-summary-march-12-2025.eml` — related, 24%
- **#8** (2 docs)
  - `diligence/cybersecurity-tuck-in/documents/7.0 Regulatory and Government Approvals/7.3 Israel Innovation Authority Grants/program-75220-approval-notice-and-milestone-schedule.eml`
  - `diligence/cybersecurity-tuck-in/documents/7.0 Regulatory and Government Approvals/7.3 Israel Innovation Authority Grants/iia-program-75220-application-intake-confirmation-runtime-risk-priorit.eml` — related, 20%
- **#9** (2 docs)
  - `diligence/grocery-horizontal-merger/documents/1.0 Transaction Documents/1.3 Antitrust and Regulatory Deal Filings/cottonwood-final-pre-vdr-regulatory-correspondence-upload-notice.eml`
  - `diligence/grocery-horizontal-merger/documents/1.0 Transaction Documents/1.3 Antitrust and Regulatory Deal Filings/cottonwood-antitrust-correspondence-index-transmittal.eml` — related, 30%
- **#10** (2 docs)
  - `diligence/grocery-horizontal-merger/documents/6.0 Commercial Contracts Supply Chain and Retail Operations/6.1 Material Vendor Customer and Pharmacy Network Contracts/consnack-trade-funding-assignment-follow-up-july-2024.eml`
  - `diligence/grocery-horizontal-merger/documents/6.0 Commercial Contracts Supply Chain and Retail Operations/6.1 Material Vendor Customer and Pharmacy Network Contracts/consnack-change-of-control-consent-request-thread-february-2024.eml` — related, 30%
- **#11** (2 docs)
  - `diligence/oil-gas-horizontal-merger/documents/10.0 Environmental HSE and Legacy Liabilities/10.3 Bramford UST and Retail Environmental Files/bramford-reimbursement-submission-february-2024-ust-package.eml`
  - `diligence/oil-gas-horizontal-merger/documents/10.0 Environmental HSE and Legacy Liabilities/10.3 Bramford UST and Retail Environmental Files/bramford-reimbursement-submission-november-2023-ust-package.eml` — related, 29%
- **#12** (2 docs)
  - `diligence/oil-gas-horizontal-merger/documents/11.0 Litigation and Disputes/11.1 Corentyne-Ipomoea ROFR ICC Arbitration/2024-04-02-icc-secretariat-correspondence-respondents-co-arbitrator-di.eml`
  - `diligence/oil-gas-horizontal-merger/documents/11.0 Litigation and Disputes/11.1 Corentyne-Ipomoea ROFR ICC Arbitration/2024-03-29-icc-secretariat-correspondence-claimants-co-arbitrator-disc.eml` — similar, 52%
- **#13** (2 docs)
  - `diligence/oil-gas-horizontal-merger/documents/11.0 Litigation and Disputes/11.3 Halbrook Corvallis and Commercial Disputes/sdtx-docket-export-halbrook-ocean-v-kestrel-operating-through-may-24-2.eml`
  - `diligence/oil-gas-horizontal-merger/documents/11.0 Litigation and Disputes/11.3 Halbrook Corvallis and Commercial Disputes/joint-letter-to-court-discovery-dispute-trailblazer-dayrate-records.eml` — related, 21%
- **#14** (2 docs)
  - `diligence/oil-gas-horizontal-merger/documents/12.0 Regulatory Antitrust Permits and Trade Compliance/12.1 Antitrust and Competition Filings/kestrel-second-request-rolling-production-cover-email-2-executive-cust.eml`
  - `diligence/oil-gas-horizontal-merger/documents/12.0 Regulatory Antitrust Permits and Trade Compliance/12.1 Antitrust and Competition Filings/kestrel-second-request-rolling-production-cover-email-1.eml` — related, 24%
- **#15** (2 docs)
  - `diligence/oil-gas-horizontal-merger/documents/3.0 Capitalization Securities and Incentive Equity/3.4 Public Securities and Ownership Filings/nyse-inquiry-response-kpc-ticker-and-cusip-after-merger-announcement.eml`
  - `diligence/oil-gas-horizontal-merger/documents/3.0 Capitalization Securities and Incentive Equity/3.4 Public Securities and Ownership Filings/nyse-listed-company-notification-meridian-merger-announcement-coordina.eml` — related, 23%
- **#16** (2 docs)
  - `diligence/oil-gas-horizontal-merger/documents/8.0 Material Commercial Contracts/8.5 Contract Correspondence Notices and Demands/2023-10-26-fifth-avenue-tower-notice-of-announced-merger.eml`
  - `diligence/oil-gas-horizontal-merger/documents/9.0 Real Property and Facilities/9.3 Landlord Correspondence Estoppels and Consents/2023-10-26-notice-of-announced-merger-with-meridian-energy-group-inc-f.eml` — related, 23%
- **#17** (2 docs)
  - `diligence/pharma-pipeline-acquisition/documents/12.0 Human Resources and Benefits/12.4 Consultants Contractors and Independent Contractor Program/craig-sedgwick-consulting-term-correspondence-july-31-2023.eml`
  - `diligence/pharma-pipeline-acquisition/documents/1.0 Transaction/1.3 Consents Notices and Interim Covenant Tracking/craig-sedgwick-consulting-arrangement-demand-letter-2023-07-31.eml` — related, 23%
- **#18** (2 docs)
  - `diligence/restaurant-pe-buyout/documents/6.0 Supply Chain Purchasing and Beverage/6.3 Beverage Program Agreements/meadowbrook-beverages-reservation-of-rights-on-non-renewal-notice-july.eml`
  - `diligence/restaurant-pe-buyout/documents/6.0 Supply Chain Purchasing and Beverage/6.3 Beverage Program Agreements/meadowbrook-beverages-non-renewal-notice-and-delivery-proof-july-2023.eml` — related, 26%
- **#19** (2 docs)
  - `diligence/sports-media-consolidation/documents/6.0 Material Commercial Contracts/6.2 GSA and Sereva Event Framework/iwe-response-to-gsa-november-2023-event-comments.eml`
  - `diligence/sports-media-consolidation/documents/6.0 Material Commercial Contracts/6.2 GSA and Sereva Event Framework/gsa-comments-on-november-2023-event-package.eml` — related, 20%

### Text

- **#1** (8 docs)
  - `diligence/restaurant-pe-buyout/documents/7.0 Technology Data Privacy and Cybersecurity/7.3 Cybersecurity Incidents and Security Committee/boardwalknext-mobile-sdk-configuration-export-ios-8-3-3-and-android-8-.txt`
  - `diligence/restaurant-pe-buyout/documents/7.0 Technology Data Privacy and Cybersecurity/7.3 Cybersecurity Incidents and Security Committee/boardwalknext-mobile-sdk-configuration-export-ios-8-4-2-and-android-8-.txt` — related, 23%
  - `diligence/restaurant-pe-buyout/documents/7.0 Technology Data Privacy and Cybersecurity/7.3 Cybersecurity Incidents and Security Committee/boardwalknext-mobile-sdk-configuration-export-ios-8-6-1-and-android-8-.txt` — related, 21%
  - `diligence/restaurant-pe-buyout/documents/7.0 Technology Data Privacy and Cybersecurity/7.3 Cybersecurity Incidents and Security Committee/boardwalknext-mobile-sdk-configuration-export-ios-8-2-0-and-android-8-.txt` — related, 42%
  - `diligence/restaurant-pe-buyout/documents/7.0 Technology Data Privacy and Cybersecurity/7.3 Cybersecurity Incidents and Security Committee/boardwalknext-mobile-sdk-configuration-export-ios-8-5-0-and-android-8-.txt` — related, 23%
  - `diligence/restaurant-pe-buyout/documents/7.0 Technology Data Privacy and Cybersecurity/7.3 Cybersecurity Incidents and Security Committee/boardwalknext-mobile-sdk-configuration-export-ios-8-0-0-and-android-8-.txt` — related, 25%
  - `diligence/restaurant-pe-buyout/documents/7.0 Technology Data Privacy and Cybersecurity/7.3 Cybersecurity Incidents and Security Committee/boardwalknext-mobile-sdk-configuration-export-ios-8-1-0-and-android-8-.txt` — related, 34%
  - `diligence/restaurant-pe-buyout/documents/7.0 Technology Data Privacy and Cybersecurity/7.3 Cybersecurity Incidents and Security Committee/boardwalknext-mobile-sdk-configuration-export-ios-7-2-0-and-android-7-.txt` — related, 20%
- **#2** (3 docs)
  - `diligence/aerospace-vertical-integration/documents/11.0 Privacy Cybersecurity and IT/11.2 Systems Access Retention and Data Flows/clearpreference-cmp-production-export-prairieaero-com-2024-q1.txt`
  - `diligence/aerospace-vertical-integration/documents/11.0 Privacy Cybersecurity and IT/11.2 Systems Access Retention and Data Flows/clearpreference-cmp-production-export-prairieaero-com-2023-q4.txt` — related, 27%
  - `diligence/aerospace-vertical-integration/documents/11.0 Privacy Cybersecurity and IT/11.2 Systems Access Retention and Data Flows/clearpreference-cmp-production-export-prairieaero-com-2023-q3.txt` — related, 20%
- **#3** (3 docs)
  - `diligence/media-recap/documents/7.0 Content Rights Intellectual Property and Technology/7.4 Software IP Engineering and Open Source/project-compass-ad-decisioner-v2-2-open-source-license-inventory.txt`
  - `diligence/media-recap/documents/7.0 Content Rights Intellectual Property and Technology/7.4 Software IP Engineering and Open Source/streamone-connected-tv-sdk-v3-9-0-third-party-notices.txt` — related, 22%
  - `diligence/media-recap/documents/7.0 Content Rights Intellectual Property and Technology/7.4 Software IP Engineering and Open Source/streamone-web-app-2024-07-open-source-license-inventory.txt` — related, 23%
- **#4** (2 docs)
  - `diligence/enterprise-software-diversification/documents/11.0 Regulatory Approvals Government Contracts and Trade/11.4 Federal Contracting and Public Sector Registrations/sam-gov-entity-registration-record-novavault-federal-systems-inc-june-.txt`
  - `diligence/enterprise-software-diversification/documents/11.0 Regulatory Approvals Government Contracts and Trade/11.4 Federal Contracting and Public Sector Registrations/sam-gov-entity-registration-record-novavault-federal-systems-inc-may-2.txt` — related, 36%
- **#5** (2 docs)
  - `diligence/pharma-pipeline-acquisition/documents/8.0 Intellectual Property/8.4 Software Data and Digital IP Rights/lymvedan-rems-prescriber-certification-service-package-lock-snapshot-2.txt`
  - `diligence/pharma-pipeline-acquisition/documents/8.0 Intellectual Property/8.4 Software Data and Digital IP Rights/kestrellink-rems-rules-service-npm-shrinkwrap-snapshot-2023-08-08.txt` — related, 24%
