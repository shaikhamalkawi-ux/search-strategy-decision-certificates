# Source-only replay of cost and dependence diagnostics (R23–R24)

This workflow reproduces two retrospective analyses already included in the adopted R32 scientific manuscript. It does not add a new cohort, fit a new policy, measure screening time, or claim statistical independence. The incumbent, four fixed ranking alternatives (including the incumbent), count objective and tolerance 3 remain unchanged. All 15 previously admitted SYNERGY+ reviews, three caps, six inherited schedules and the R23 one-step expected-regret comparator are retained.

## Reproduce

From the repository root, with Python 3.13.5:

```sh
python -m pip install -r reproduction/cost_dependence/requirements.txt
python reproduction/cost_dependence/run_cost_dependence.py --download --out /path/to/new-private-output
```

The source driver downloads 45 publisher members to reconstruct the 15 exact external wrappers using the existing primary source kit, and the 26 development label tables to reconstruct the frozen 166,085-identifier exclusion list. It verifies the source hashes and the original exclusion digest, then reconstructs the 45 fixed portfolios, 270 inherited count/tolerance-3 trajectories and 15 admitted-review metadata rows. Canonical digests must match the exact historical R19 inputs. The original R23 computation and independent verifier run from those reconstructed inputs. R24 consumes the freshly generated R23 results and reconstructs the admission, domain, overlap, cost and deletion diagnostics. This is replay of the frozen admitted panel, not a new search for independent reviews, a fresh review-level admission exercise, or a new training experiment.

The original R23 scripts and R24 verifier are preserved byte-for-byte. R24's legacy nested-private-archive extraction is replaced by the verified reconstructed local workspace; its `archive_manifest_members` metadata field is omitted because that archive is not opened. No scientific operation is changed. All six R23 result files and the twelve R24 result files other than QA must match their frozen byte-level hashes. Every scientific R24 QA field must also match. The original archive hashes and file lineage are recorded in `reference_lock.json`. The fresh original-script replay using previously acquired source wrappers independently reproduced all thirteen original R24 files, including the original QA metadata.

The output directory must not exist. If the exact original wrappers and historical exclusion file are already lawfully available, the alternative local input route is:

```sh
python reproduction/cost_dependence/run_cost_dependence.py --raw-dir /path/to/wrappers --historical-ids /path/to/old_synergy_ids.txt --out /path/to/new-private-output
```

Both paths enforce the exact frozen checksums. For a verified publisher cache, use `--cache /path/to/cache` without `--download`. Generated data, identifier lists, record-level labels, trajectories, cost metadata, and review crosswalks remain in the private output directory; none are bundled or uploaded as workflow artifacts. Do not redistribute publisher text, third-party records, or generated private outputs unless separately cleared. A mismatch or unavailable publisher member is a failed gate, not permission to substitute another version.

## Interpretation

The three R23 cost units are hypothetical proxies: unit; 100 plus title/abstract whitespace word count; the latter plus 300 for missing abstract. Existing policies are evaluated without cost retuning. The R24 review deletions, domain groupings (archived OpenAlex publication domains), and overlap graphs are finite descriptive sensitivity diagnostics within the same previously exposed cohort, not new independent external validation. No measured human time, universal superiority, complete search recall, or population-level statistical coverage is claimed. The code licence and archived DOI remain subject to author approval. See `local_original_replay_QA.json` for the independently re-executed original-script result and `local_portable_replay_QA.json` for the portable workflow's verified local scope. Fresh publisher retrieval and full R23/R24 replay passed in [run 47682273737](https://github.com/shaikhamalkawi-ux/search-strategy-decision-certificates/actions/runs/47682273737), exact commit `1952e65f8e777aa5f51f1405948326203ab7166e`. See `tests/cost_dependence_online_QA.json` from the repository root.
