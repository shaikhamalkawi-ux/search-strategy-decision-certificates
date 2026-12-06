# Primary case parity and R25/R26 software conformance

This independent orchestration checks the 246-row R30 primary case commitment and re-executes the historical R25 packet and R26 resumable-session verification functions using source-reconstructed plans, labels, disclosure trajectories and Boolean pairs. It does not change the issuer, policy, or separate verifiers in `../primary/decision_tool/tool/`.

From the repository root, with Python 3.13.5:

```sh
python -m pip install -r reproduction/primary/requirements.txt -r reproduction/boolean/requirements.txt
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python reproduction/conformance/run_conformance.py --download --out /path/to/new-private-output
```

The driver checks the unchanged source and plan locks, reconstructs R18/R19 trajectories, verifies the original primary case fields and both aggregate rows, and runs the R25 verification against the matched R19 trajectories and all source-reconstructed R22 pairs. The R26 policy checker replays each recommendation from disclosed labels only; the session regression additionally exercises the resumable CLI, malformed sessions, strict imports, and interruption/restart behavior. The two historical predecessor defects are tested using the original legacy CSV adapter only inside an isolated regression fixture. **Never use the legacy adapter operationally.** The current R26 implementation is unchanged.

`reference_lock.json` records exact frozen counts, source-function AST lineage, tool hashes, and six private illustrative example digests, not their record identities. The original verification functions are retained in `frozen/`; the new driver binds the original archive-reading interfaces to regenerated private data. An original archive-manifest count is not asserted for regenerated inputs. The separate primary checker explicitly matches all 20 fields of each of the 246 cases, including plan and disclosure-trace hashes. Original archives and raw texts are not redistributed. All generated outputs (including private illustrative examples) must remain outside the repository. No raw data or generated record-level outputs are uploaded as workflow artifacts. Failure must not be repaired by changing a historical result lock.

For a verified local acquisition, `--raw` accepts the exact 18 ranking wrappers, and `--boolean-raw` accepts the five exact PV/BDD source workbooks. `--cache` accepts the checksum-addressed ranking-source cache; the Boolean runner obtains its sources separately. A private archived-plan fixture can be tested with `--fixture-cases` and `--verified-boolean-results` (all R22 output hashes are checked); this is an offline regression, not fresh source acquisition. A complete publisher-based replay was independently executed; see the run-linked receipt below.

Scope: reproduction of previously frozen software checks and primary numerical comparisons, not new empirical evidence, correctness of human judgments, measured reviewer time, general recall, or human usability. Code licensing and archival DOI remain pending approval.

## Observed local verification

The complete offline regression passed on 6 December 2026 using digest-matched archived fixed portfolios and the previously source-reconstructed, hash-verified R22 files. All 246 primary paths (4,920 fields, 32,919 independent prefix checks), 2,160 R25 external endpoints, 105,200 Boolean endpoints, 51,734 distinct Boolean packet states, six exact illustrative examples, 33 rejection checks, 1,968 R26 target-focused paths, 128,509 ordered recommendations, 2,309 separate checkpoint checks and the entire original session regression matched. See `local_replay_QA.json`. The fresh publisher-source run also passed on 6 December 2026 ([run 47688062632](https://github.com/shaikhamalkawi-ux/search-strategy-decision-certificates/actions/runs/47688062632)); see `../../tests/conformance_online_QA.json`. All recorded numerical and conformance counts matched the local regression.
