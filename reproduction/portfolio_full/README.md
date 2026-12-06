# Complete fixed-portfolio replay: R17, R18 and R19

This verified source-only workflow reconstructs the original four-list portfolios for the 26 SYNERGY v1 development reviews and 15 SYNERGY+ v3 external reviews, at the three locked screening caps. It retains the exact count and identity objectives, four tolerances (0, 1, 3, 5), original comparator policies, and the R17 tie-exact hindsight task. No new experiment, parameter, cohort, labels, or result is introduced.

## Reproduce from the publisher sources

From the repository root, with Python 3.13.5 and the pinned numeric dependencies:

```sh
python -m pip install -r reproduction/primary/requirements.txt
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python reproduction/portfolio_full/run_portfolio.py --download --out /path/to/new-private-output
```

The driver verifies all 177 publisher members in the 18 frozen source wrappers (132 development and 45 external members). It reconstructs the historical exclusion list from the original development label files, then rebuilds the 78 development and 45 external portfolios and checks their canonical reference digests. `--raw` accepts a directory containing the exact 18 wrappers; `--cache` accepts the verified SHA-named publisher member cache. No substituted versions are permitted. The output directory must be new. No private archive is required by the publisher route.

The R17 exact witness solver and the R19 audit-case and summary routines are curated directly from the frozen source files with exact function AST parity. The existing R16/R18 policy functions remain unchanged. The independent witness verifier checks feasible integer witnesses, nonnegative rational dual multipliers and the matching integer lower bound; different valid minimum witnesses need not contain identical IDs. Exact mathematical target facts and minima must match the historical commitments. The separate prefix verifier checks every development target-policy and external policy state using signed membership, with independent direct checks at initial, half and final states. All development baseline costs and half-threshold values included in the R18 rows also match the archived rows.

The local fixture replay passed 2,490 target facts (1,580 exact feasible and 910 infeasible), 780 exact hindsight minima, 1,248 R18 case rows and trajectories, 2,160 R19 case rows and trajectories, 32 and 96 summary rows respectively, and 219,765 independent prefix checks. Both historical synthetic suites reproduced their recorded counts. This local test used the exact archived plans as a fixture rather than fresh source acquisition. The private fixture is not distributed. A fresh end-to-end publisher reconstruction also passed on 6 December 2026 ([GitHub Actions run 47684911526](https://github.com/shaikhamalkawi-ux/search-strategy-decision-certificates/actions/runs/47684911526)): 177 verified publisher members, 18 reconstructed wrappers, 26 development and 15 external reviews, all reference rows and 219,765 independent prefix checks. See `tests/portfolio_full_online_QA.json` in the repository root. `reference_lock.json` contains digest commitments and code lineage, not private source lists or labels. Generated case counts and summaries are saved only to the caller's output directory; no source texts, ranked identities, private traces or witness IDs are published as workflow artifacts.

Scope: this is fixed-portfolio reproduction, not new independent empirical validation or a measurement of human time. The R14 six-order ranking-context experiment and R20 post-hoc alias audit have a separate candidate workflow in `reproduction/ranking_alias/`; its full source replay status is tracked separately. The private historical archive remains authoritative; no manuscript changes or new scientific release are made by this code. Code licensing and DOI remain pending approval.
