# 127 Keywords — R30 reviewer primary replay kit

**Prepared for private author/reviewer assessment; public release and code license are not authorized.** This is a curated, independently runnable replay of the primary count-objective comparison in the unchanged R28 manuscript, *Certifying Search-Strategy Revisions under Incomplete Screening: Evidence Preservation and Minimum Sufficient Audit Costs*. R27 is the frozen scientific baseline; R26 remains the executable decision tool; R29 remains the complete private reproduction staging archive. R30 is a distribution/reproduction improvement, not a new scientific experiment, a new manuscript, or a published repository.

## What this kit reproduces

The primary comparison is R18's `estimated_winner` policy versus R16's `greedy_safe_regret` policy at tolerance 3, on the four frozen retrieval lists (BM25 title, BM25 expansion, Rocchio, shared-prefix TF-IDF). The 26 development and 15 external reviews produce 123 portfolios and 246 primary decision paths (three screening budgets, two policies). The external cohort and the exclusion rules are frozen to the primary R19/R20 analysis. The source ID exclusion list is re-derived from the original 26 development label files and checked against the archived digest, rather than supplied as a record list. This does **not** redo the initial candidate-discovery/review-identity screen or the later DOI/PMID sensitivity analysis.

The code extracts 17 unchanged function definitions from the source-verified R19 kit; their ASTs were checked for exact parity. Only the surrounding orchestration is new. It uses the same deterministic rankings and policies and checks the first tolerance-3 certificate, along with all its earlier decision states. The original R16 comparator computes a full trajectory retrospectively; its cost is charged only up to its first tolerance-3 state, as in the published-analysis baseline. Neither audit policy has access to an undisclosed label except via its disclosure function. Full labels are available in retrospective evaluation to check the certificates, not to choose queries. Canonical hashes of all four lists (including ordered identity/label pairs) and both primary disclosure traces are checked against archived R14/R16/R18/R19 outputs; the sequences themselves are not distributed. `reference/primary_cases.csv` contains review-level case summaries and digests, not article-level rows.

## Start in a clean directory

Use Python 3.13.5 with the pinned direct dependencies in `requirements.txt` for the tested replay environment (source restoration and the R26 tool need only the Python standard library). Do not use `python -O`; assertions are part of the audit. The recorded environment is not a cross-platform lock. Use a working directory **outside** the extracted kit for caches, sources, and regenerated outputs. Allow roughly 650 MB each for raw sources and the verified cache, plus temporary memory for parsing nested archives. All results are retrospective finite-pool replays, not live database search or measured human time.

```sh
python verify_kit.py
python -m pip install -r requirements.txt
python source_kit/test_restore.py
# Option A: obtain exact publisher files (network and remote availability required).
python source_kit/restore_sources.py --cache ../cache --out ../raw --download
# Option B: use previously acquired exact source members named by SHA-256.
# python source_kit/restore_sources.py --cache ../cache --out ../raw
python replay_primary.py --raw ../raw --out ../primary_replay
```

Restoration uses stable publisher endpoints from the included R29 source kit, not a private Drive account. The R29 and R30 tests use already preserved verified publisher member bytes; they do not establish that every remote endpoint remains reachable today. The source kit restores the 18 exact ranking wrappers and five Boolean XLSX inputs; the latter are not used in the primary replay. The optional three SR4CS lineage files are not required. Any missing, altered or unavailable source is a blocker, not permission to substitute a newer release. Successful execution emits `primary_cases.csv` and `QA.json` in the new output directory and confirms the aggregate reductions. No raw text, label list or full ranking trace is written to the kit or the output directory by `replay_primary.py`.

## Expected primary result

| Cohort | Review-level portfolios | Reference additional judgments | Target additional judgments | Incumbent judgments | Additional reduction | Total reduction |
|---|---:|---:|---:|---:|---:|---:|
| Development | 78 | 16,189 | 9,835 | 27,120 | 39.25% | 14.67% |
| External | 45 | 4,029 | 2,620 | 8,268 | 34.97% | 11.46% |

Repeated portfolios share records, so these are cumulative judgment occurrences, not unique papers or measured reading time. The external review-level wins/ties/losses are 13/1/1, and the development values are 22/4/0. No claim of universal superiority or identification of a world-literature gap is made.

## Practical decision tool

`decision_tool/` is an unchanged extraction of the R26 standalone release (including synthetic examples only). Follow its README to create or resume a local session and verify an audit packet. For a quick check, from that directory run `python tool/verify_session.py examples/portfolio_session_completed.json` and `python tool/verify_packet.py examples/template_certificate.json`. The tool is not a search engine and does not validate the correctness of human labels. No actual prospective human usage study has been conducted.

## What is not reproduced here

The manuscript, supplement, complete figures/tables, and author-only forms remain in the separately preserved R28 preparation package. This compact kit is deliberately **not** a replacement for the complete evidence chain in R29. R14 six-method benchmark, R15 exact winner/tie-break, R17 minimum-witness solver, R22 Boolean category and bounded-label-error analyses, R23 weighted costs/extra comparator, R24 subgroup/dependence diagnostics, R26 full session conformance, and R27 prospective tasks are not fully rerun by this kit. Their private reproducibility procedures and previously verified outputs remain archived. In particular, the four-list audit does not certify future adaptive active-learning trajectories. See `reference/frozen_lineage.json` and the R29 staging map for provenance.

## Release boundary

The file manifest is an integrity inventory, not a license or legal clearance. The curated archive excludes private project locators, raw works, XLSX source payloads, OpenAlex record lists, per-record disclosure sequences, old acquisition reports, nested legacy evidence archives, and prospective participant/answer-key packages. Review identifiers and case-level aggregate counts/digests are retained to permit comparison. The source kit retains public-source attribution and structural ZIP reconstruction metadata. No public deposit, DOI, journal submission or author declarations have been made. Owner/institution approval of an OSI-approved license and clearance of the retained derived material are required before any public redistribution. The manuscript's Data and code availability statement must be amended after an actual versioned deposit. Keep the complete private archive private.
