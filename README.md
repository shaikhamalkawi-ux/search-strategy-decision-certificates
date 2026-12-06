# Search Strategy Decision Certificates

Research companion to **Certifying search-strategy revisions under incomplete screening**.

**Research software and reproducibility candidate (R32 scientific baseline).** This repository provides the browser demonstration and the compact primary replay workflow. It is not a claim of journal acceptance, a permanent DOI deposit, or complete reproduction of every analysis in the manuscript.

**Repository:** https://github.com/shaikhamalkawi-ux/search-strategy-decision-certificates

**Browser application:** [Open the HTML interface](https://shaikhamalkawi-ux.github.io/search-strategy-decision-certificates/). The site is configured to publish `docs/` from `main`. The identical standalone interface is also available at `index.html` in the repository root. Deployment and live-browser checks are tracked separately. Python is retained for scientific reproduction and independent verification; it is not required by the browser user.

## Interactive application

Open `index.html` in a modern browser or serve this directory with `python -m http.server 8000` (then open `http://localhost:8000`). No server-side computations or credentials are required. The site is static; `docs/index.html` is the Pages entry point and is byte-identical to the root `index.html`. For the easiest example, click **Load and start example**, then **Use synthetic judgment** twice. The incumbent has four adjudicated records; after E=1 and F=1 the chosen list is `expanded`, the certified regret is zero and G remains unknown. Alternatively, select **Run complete example** to demonstrate both synthetic judgments automatically. Labels are invented for teaching, not empirical data.

Use **Edit example inputs** to enter your own fixed, deduplicated, equal-length lists (2–8, up to 2,000 IDs per list), fully adjudicated incumbent, count-regret tolerance and optional incumbent-positive identity constraint. Plan/record identifiers are restricted to printable ASCII; commas, colons and equals signs are delimiters in the form. The eligibility criterion and list membership must be frozen. Every unknown record can be disclosed only when suggested. The selected plan is never worse than the incumbent under the finite binary completion model; the heuristic target is not itself a certified choice. Export the input or packet before resetting. The decision-packet digest uses Web Crypto, which requires HTTPS or another secure context. The Python verifier is independent of the browser implementation.

The browser supports portfolio count and optional identity retention. The complete original Python tool additionally supports pairwise Boolean and category contracts, error sensitivity where specified, and hash-linked resumable sessions. The browser is a teaching and practical decision interface, not a search engine or a human usability evaluation. It does not prove recall, literature gaps, global coverage, future adaptive ranking performance or screening-time savings.

### Dashboard interface 1.1

The enhanced HTML interface retains the original frozen arithmetic, target policies and decision-packet schema. It provides exact per-list count intervals, screening coverage within the eligible union, incumbent upper-loss bounds, a binding-rival explanation, and a chronological session ledger. Comparison and history CSV exports are derived views; text identifiers that could be interpreted as spreadsheet formulas are escaped. The printable report and editable session ledger are not signed certificates. Use the original packet and Python verifier for independent arithmetic verification. The one-click demonstration only discloses invented labels, never labels from user-supplied data. Undo removes the most recent additional judgment and recalculates the same policy from the remaining state.

Rebuild the identical standalone files with `python web/build_html.py`. Run `python tests/test_dashboard.py` with Playwright and Chromium for the enhanced interface smoke test. See `tests/dashboard_QA.json` for the observed local test scope and its HTTPS limitation. No empirical validation or human usability claim has been added.

## Code and primary reproduction

- `web/core.js`: JavaScript port of the frozen exact finite-list certificate and the two target policies; `web/ui.html` is the source template for the single-file `index.html`.
- `reproduction/primary/`: byte-identical R30 compact primary replay candidate, including the original R26 decision tool and synthetic examples. It does not bundle raw article text, raw source workbooks, private projections, or private archive payloads. Its original internal manifest is retained unchanged.
- `tests/`: synthetic arithmetic, recommendation, digest, independent enumeration and local UI checks. Use Python 3.13 and Node.js to match the tested floating-point summation environment. These are software checks only.
- `docs/`: publication coverage, source rights, and planned deployment information.

Quick verification (run from the repository root):

```sh
python tests/test_browser_core.py
python reproduction/primary/verify_kit.py
cd reproduction/primary/decision_tool
python tool/verify_session.py examples/portfolio_session_completed.json
python tool/verify_packet.py examples/template_certificate.json
```

For a packet downloaded from the web tool, use `python tool/verify_packet.py /path/to/search_certificate_packet.json`. A valid digest and exact conditional arithmetic do not authenticate the source or human judgments. For full instructions for the original primary source-only workflow, use [its README](reproduction/primary/README.md). It verifies exact publisher members, reconstructs original input containers and checks the 246 frozen primary case rows. Remote retrieval availability is a separate condition; a different release must not be substituted. The raw empirical replay was **not** re-executed in this staging task.

## Coverage and data rights

The compact workflow covers the primary SYNERGY-family comparison, not every secondary result. The [CLEF source-only replay](reproduction/clef/README.md) passed a fresh online run on 6 December 2026 ([GitHub Actions 47661300122](https://github.com/shaikhamalkawi-ux/search-strategy-decision-certificates/actions/runs/47661300122)): 38 pinned CLEF files, 83 prior publisher members, 28 projections, all 336 paired rows and 11/11 locked scientific output files reproduced. The source adapter and original identity gate were verified without distributing private projections. See `tests/clef_online_QA.json` for the run-linked evidence. The [Boolean/category replay](reproduction/boolean/README.md) rebuilds R6 and matched R7B query inputs from the five exact PV/BDD source workbooks and runs unchanged R22 production and independent verification. Fresh local reconstruction passed 34/34 frozen output hashes, 1,957 pair ledgers and 52,600 checks each for category contracts and error sensitivity. The successful local run used checksum-verified existing workbooks, not a new publisher download. A fresh direct-publisher replay also passed all 34 output hashes and both sets of 52,600 endpoint checks ([GitHub Actions 47680793158](https://github.com/shaikhamalkawi-ux/search-strategy-decision-certificates/actions/runs/47680793158)). The [cost and dependence workflow](reproduction/cost_dependence/README.md) reconstructs R23/R24 from the frozen external panel. The local original-script replay matched all 19 result files; the portable workflow rebuilds 45 plans and 270 inherited paths, with exact reference locks. Fresh publisher replay also passed ([GitHub Actions 47682273737](https://github.com/shaikhamalkawi-ux/search-strategy-decision-certificates/actions/runs/47682273737)), with all 6 R23 and 12 R24 non-QA output hashes and all R24 scientific QA fields matched. The [full fixed-portfolio replay](reproduction/portfolio_full/README.md) adds the R17 exact hindsight minima and all R18/R19 count/identity tolerances and comparator results. Local archived-plan fixture replay passed 2,490 mathematical target facts, 780 exact minima, 1,248 development target trajectories, 2,160 external trajectories and 219,765 independent prefix checks. Fresh publisher replay also passed ([GitHub Actions 47684911526](https://github.com/shaikhamalkawi-ux/search-strategy-decision-certificates/actions/runs/47684911526)): 177 publisher members in 18 wrappers and identical mathematical target, trajectory, summary and independent verification commitments. The [ranking-context and DOI/PMID alias candidate](reproduction/ranking_alias/README.md) adds a source-only adapter for R14 and R20, with frozen code and digest locks. Synthetic checks pass; a complete fresh publisher replay is still pending. See [reproduction coverage](docs/REPRODUCTION_SCOPE.md) and [source rights](reproduction/primary/source_kit/SOURCE_RIGHTS.md). All protected material remains in the private scientific archive. Public-source locators, hashes, synthetic examples and reviewed derived outputs can support reproducibility without redistributing source article text. No public redistribution of third-party full texts, abstracts, private projections, or uncleared record-level material is authorized by this package. Do not claim complete reproduction until every reported analysis is covered by a clean, tested source-reconstruction route or an explicitly justified and permitted access condition.

## License and citation

The repository contents are publicly readable. An OSI-approved code licence (MIT proposed) remains subject to explicit rights-holder approval; no licence grant is implied by public access. A version-specific archival DOI and the final citation are pending. Respect the upstream data terms and obtain original source files from the recorded providers.
