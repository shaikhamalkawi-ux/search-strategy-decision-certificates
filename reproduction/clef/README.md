# CLEF 2019 source-only replay candidate

This folder implements a portable source-reconstruction adapter for the locked R31 experiment reported in the R32 scientific baseline. The decision policies, mathematical constraints and reported results are unchanged. It does not distribute the private R31 projections, historical review registry, matched PubMed ID set, source article text, or raw publisher files.

## Run

Use Python 3.13.5, as for the original replay. The Python standard library is sufficient. From the repository root:

```sh
python reproduction/clef/test_source_adapter.py
python reproduction/clef/run_transfer.py --cache ../clef-cache --out ../clef-replay --download
```

Without `--download`, the verified cache must already contain the exact source files. The `clef/` subfolder uses Git blob SHA-1 filenames; `publisher/` uses the original publisher registry SHA-256 filenames. Store these caches and the output directory outside the repository. Do not commit or redistribute acquired raw sources or the record-level output without separate rights clearance. No login, Google Drive, or private projection is required by the source adapter. Network availability and the exact source versions are required. The output directory must be new. Do not use `python -O`.

The adapter retrieves 38 pinned CLEF files (19,572,467 bytes) and verifies Git blob SHA-1 and byte size. It reconstructs the 28 common-universe projections from source topic PIDs, binary content qrels, and four archived Sheffield rankings. No absent label is inferred to be negative. Every canonical projection must match its R31 digest.

It also retrieves only the 83 exact prior metadata/label members needed for the original identity exclusion (about 27.7 MB), using the existing primary source kit's registered publisher URLs and digests. It reconstructs the original 1,240-entry review registry and 15 external review identities, verifies the prior PMID-union digest and the matched-exclusion digest, and rejects an identity overlap inconsistent with the frozen R31 gate. It does not silently substitute another data version, relax the admission rules, or redistribute source payloads.

`run_transfer.py` preserves the original R31 calculation body and reuses the same byte-identical primary policy functions. It reconstructs all 336 paired portfolio/tolerance comparisons, the dependence diagnostic, and the eleven reference output digests. The output `replay_parity.json` is written only after all eleven hashes match. The QA file itself records the new input route and is not expected to equal the legacy private-snapshot QA.

## Current verification scope

- Synthetic source-reader tests exercise valid parsing, missing/corrupt sources, duplicates, incomplete ranking coverage, and projection-digest mismatches.
- The new calculation body has already been independently replayed against the **existing private, verified R31 projections and exclusion set**: 28/28 projections and 11/11 locked result files matched exactly, including all 336 paired rows. See `offline_replay_QA.json`. This is not a new raw download or historical gate reconstruction.
- The fresh source-only online workflow passed both acquisition and historical-gate reconstruction ([run 47661300122](https://github.com/shaikhamalkawi-ux/search-strategy-decision-certificates/actions/runs/47661300122)); see `tests/clef_online_QA.json`. A network, source, parser or identity mismatch is a blocking failure; no inferred success or automatic fallback is allowed. The GitHub Actions check does not publish the downloaded raw data, local outputs, or record-level artifacts.

The frozen primary comparison at tolerance 3 is unchanged (5,454 versus 2,625 additional judgments; total costs 16,879 versus 14,050). Topics and budgets share records; no independent-sample or time-saving claim is made. The original dependence caveat and all unfavorable results remain. The published rankings are fixed inputs, not newly trained retrieval models. The pinned CLEF source is https://github.com/CLEF-TAR/tar/tree/dbc13d02bb3e2f8ebc90e62ff47f5eb591e5ca20 . The repository's pinned MIT license does not independently establish rights to every third-party source item. See the main repository and primary source rights file. Code licensing and archival DOI remain pending. This extension does not itself complete the manuscript's remaining secondary analyses.
