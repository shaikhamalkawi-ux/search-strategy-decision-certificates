# Search Strategy Decision Certificates

Research companion to **Exact minimax regret certificates for systematic review search-list revisions under incomplete screening**.

**Research software and reproducibility candidate (R32 scientific baseline).** This repository provides the browser demonstration, the preserved compact primary kit, and additional source-only reproduction workflows with explicit verification receipts. It is not a claim of journal acceptance, a permanent DOI deposit, or complete reproduction of every presentation artifact.

**Repository:** https://github.com/shaikhamalkawi-ux/search-strategy-decision-certificates

**Browser application:** [Open the HTML interface](https://shaikhamalkawi-ux.github.io/search-strategy-decision-certificates/). The site is configured to publish `docs/` from `main`. The identical standalone interface is also available at `index.html` in the repository root. Deployment and live-browser checks are tracked separately. Python is retained for scientific reproduction and independent verification; it is not required by the browser user.

## EP22 English standalone workspace

[Open EP22](https://shaikhamalkawi-ux.github.io/search-strategy-decision-certificates/practical/excel.html) (Pages deployment checked separately), or download the [standalone HTML](docs/practical/ep22.html) and open it directly. It includes five Excel templates/examples, guided two-list strict-count decisions, the separate exact R35 two-list regret diagnostic, local-only exports, and the original multi-list tool as an embedded download. [Source and QA package](extensions/ep22/EP22_English_Standalone_Workspace.zip). The historical EP20 file remains at [excel_ep20.html](docs/practical/excel_ep20.html). R32 science is unchanged; R35 policy bounds, R36, and R37H remain separately scoped. Local Chromium content tests passed; direct navigation, live deployment and desktop Excel require separate verification.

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

For a packet downloaded from the web tool, use `python tool/verify_packet.py /path/to/search_certificate_packet.json`. A valid digest and exact conditional arithmetic do not authenticate the source or human judgments. For full instructions for the original primary source-only workflow, use [its README](reproduction/primary/README.md). It verifies exact publisher members, reconstructs original input containers and checks the 246 frozen primary case rows. Remote retrieval availability is a separate condition; a different release must not be substituted. The original compact kit’s staging test did not perform fresh acquisition. The later verified full fixed-portfolio workflow reproduces the same admitted panel and decision trajectories, and the separate conformance candidate checks every field in the compact primary commitment.

## Coverage and data rights

The compact workflow covers the primary SYNERGY-family comparison, not every secondary result. The [CLEF source-only replay](reproduction/clef/README.md) passed a fresh online run on 6 December 2026 ([GitHub Actions 47661300122](https://github.com/shaikhamalkawi-ux/search-strategy-decision-certificates/actions/runs/47661300122)): 38 pinned CLEF files, 83 prior publisher members, 28 projections, all 336 paired rows and 11/11 locked scientific output files reproduced. The source adapter and original identity gate were verified without distributing private projections. See `tests/clef_online_QA.json` for the run-linked evidence. The [Boolean/category replay](reproduction/boolean/README.md) rebuilds R6 and matched R7B query inputs from the five exact PV/BDD source workbooks and runs unchanged R22 production and independent verification. Fresh local reconstruction passed 34/34 frozen output hashes, 1,957 pair ledgers and 52,600 checks each for category contracts and error sensitivity. The successful local run used checksum-verified existing workbooks, not a new publisher download. A fresh direct-publisher replay also passed all 34 output hashes and both sets of 52,600 endpoint checks ([GitHub Actions 47680793158](https://github.com/shaikhamalkawi-ux/search-strategy-decision-certificates/actions/runs/47680793158)). The [cost and dependence workflow](reproduction/cost_dependence/README.md) reconstructs R23/R24 from the frozen external panel. The local original-script replay matched all 19 result files; the portable workflow rebuilds 45 plans and 270 inherited paths, with exact reference locks. Fresh publisher replay also passed ([GitHub Actions 47682273737](https://github.com/shaikhamalkawi-ux/search-strategy-decision-certificates/actions/runs/47682273737)), with all 6 R23 and 12 R24 non-QA output hashes and all R24 scientific QA fields matched. The [full fixed-portfolio replay](reproduction/portfolio_full/README.md) adds the R17 exact hindsight minima and all R18/R19 count/identity tolerances and comparator results. Local archived-plan fixture replay passed 2,490 mathematical target facts, 780 exact minima, 1,248 development target trajectories, 2,160 external trajectories and 219,765 independent prefix checks. Fresh publisher replay also passed ([GitHub Actions 47684911526](https://github.com/shaikhamalkawi-ux/search-strategy-decision-certificates/actions/runs/47684911526)): 177 publisher members in 18 wrappers and identical mathematical target, trajectory, summary and independent verification commitments. The [ranking-context and DOI/PMID alias workflow](reproduction/ranking_alias/README.md) reproduces R14 and R20 from the pinned original sources. Fresh publisher replay passed ([GitHub Actions 47686569128](https://github.com/shaikhamalkawi-ux/search-strategy-decision-certificates/actions/runs/47686569128)): 16,378 ranking table cells, 546 canonical ranking trajectories, all 15 review diagnostics and 2,160 sensitivity rows, with all frozen reference commitments matched under the declared comparison rules. See `tests/ranking_alias_online_QA.json`. The [primary and packet-session conformance candidate](reproduction/conformance/README.md) adds an explicit 246-case primary checker and reruns the original R25/R26 verification functions on regenerated inputs. The complete local regression passed; its source-only gate remains pending. The [manuscript coverage inventory](docs/MANUSCRIPT_COVERAGE.md) identifies the evidence route for every display asset; it does not claim presentation-asset regeneration. See [reproduction coverage](docs/REPRODUCTION_SCOPE.md) and [source rights](reproduction/primary/source_kit/SOURCE_RIGHTS.md). All protected material remains in the private scientific archive. Public-source locators, hashes, synthetic examples and reviewed derived outputs can support reproducibility without redistributing source article text. No public redistribution of third-party full texts, abstracts, private projections, or uncleared record-level material is authorized by this package. Do not claim complete reproduction until every reported analysis is covered by a clean, tested source-reconstruction route or an explicitly justified and permitted access condition.

## License and citation

The repository contents are publicly readable. An OSI-approved code licence (MIT proposed) remains subject to explicit rights-holder approval; no licence grant is implied by public access. A version-specific archival DOI and the final citation are pending. Respect the upstream data terms and obtain original source files from the recorded providers.

### Presentation verification

A private archive-to-presentation replay verified all 21 tables and 3 figures in R32-EP4, including 23/23 external files and all 92 inline table body cells. See the [receipt](tests/presentation_asset_QA.json) and [coverage map](docs/MANUSCRIPT_COVERAGE.md). This verifies the frozen results-to-display layer; the private manuscript and original result archives are not released here. It does not claim a public raw-source-to-PDF build.

### Source-only conformance closure

The [fresh publisher-source conformance replay](https://github.com/shaikhamalkawi-ux/search-strategy-decision-certificates/actions/runs/47688062632) passed: 177 publisher members, 18 ranking wrappers, direct acquisition of the five Boolean workbooks, 246 primary paths (4,920 fields), 2,160 external certificate endpoints, 105,200 Boolean endpoints, 128,509 ordered recommendations, and 132 resume round trips. The [coverage inventory](docs/MANUSCRIPT_COVERAGE.md) maps the 24 display assets to verified computation routes. The private archive-to-presentation verification is a separate gate, now PASS. This is not a claim of a public raw-source-to-PDF build, prospective human evaluation, full bibliographic independence, licence approval, DOI deposit, or manuscript acceptance.

## Editorial figure map

For the five-figure EP7 editorial layout, see [the updated figure-to-evidence map](docs/FIGURE_MAP_EP7.md). The EP4 coverage inventory remains a historical record of the original presentation. No computational workflow or result changed.

### Practical researcher workflow (application update)

The separate [researcher guide and two browser tools](docs/practical/index.html) support (1) a two-list strict-count comparison, including unequal-sized lists, and (2) the existing multi-list safeguarded regret comparison with equal-length lists. The intended GitHub Pages route is `/practical/` beneath the existing site; live HTTPS deployment must be verified separately. The two CSV examples contain invented records only. The update preserves the scientific decision engines and original reproduction files; the pair packet serializer now matches the original ASCII-escaped canonical JSON convention for Unicode inputs. Synthetic software checks passed 4,107 packet comparisons against the original Python issuer/verifier and 14 local browser interaction checks (one digest export used a test-only bridge). These are not prospective usability or human-time-savings results. Existing rights, licensing and archival DOI conditions remain unchanged. The application does not retrieve records, establish eligibility or authorize stopping a review.

## Current author-review companion and recent extensions (12 December 2026)

See the [current contribution and reproducibility index](docs/RECENT_CONTRIBUTIONS.md) for the P9 figure companion, finite mathematical verifier, separate R35 and R36 extensions, R37H-C4 source-lineage diagnostic, and experimental EP21 parser. These additions do not change the locked R32 manuscript results ; EP22 updates only the application layer, with EP20 preserved. The R35 public raw replay and the R36/R37H authorized-input replays have distinct verification limits. The current P9 manuscript and restricted source material remain private; no software licence or DOI is granted by this update.

## EP23 — research-title presentation

The current application uses the exact research article title, not a personal name, in the visible main heading and browser title. The EP22 scientific engine and workbook assets remain unchanged. [Versioned standalone source](docs/practical/ep23.html) and [release package](extensions/ep23/README.md). Live deployment of EP23 is not independently verified.
