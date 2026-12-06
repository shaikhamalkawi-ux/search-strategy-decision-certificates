# 127 Keywords — R26 Resumable Target Audit

R25 remains the current manuscript, and R24/R20/R22 remain the locked scientific results. R26 closes an implementation gap: the previously delivered command-line demonstration used disagreement order, whereas the experimental R18/R19 cost results used target-focused policies. The new session module ports both frozen R18 policies without tuning. The standalone arithmetic issuer and independent verifier are byte-identical to R25. No new retrieval experiment, mathematical theorem, external cohort, human screening-time measurement, or usability study is claimed.

## Start a session (Python 3.10+, standard library, offline)

Extract the standalone tool ZIP and open a terminal in its folder. Try the synthetic portfolio (four fixed equal-size lists):

```
python tool/prepare_input.py examples/portfolio_plans.csv examples/portfolio_judgments.csv --context "Synthetic portfolio; fixed eligibility and snapshot" --incumbent original --settings examples/portfolio_settings.json --output my_input.json
python tool/session.py start my_input.json my_session.json --policy estimated_winner
python tool/session.py run my_session.json --budget 2
```

For this synthetic example only, enter `1` for E and `1` for F. The decision changes from HOLD to CERTIFIED, selected plan `expanded`, guaranteed regret 0, after 2 additional labels. G remains unknown. These are invented demonstration labels, not scientific evidence. `--budget` limits the number of additional labels in that invocation; it is not a prediction of cost. At any time inspect or resume:

```
python tool/session.py next my_session.json
python tool/session.py run my_session.json --budget 10
python tool/session.py verify-order my_session.json
python tool/session.py export my_session.json --output my_packet.json
python tool/verify_session.py my_session.json
python tool/verify_packet.py my_packet.json
```

Alternatively enter one judgment with `python tool/session.py record my_session.json --id E --label 1` (only if E is the current recommendation). For a positive pair judgment with declared categories, use `--categories "rare;common"`, or explicitly `--categories ""` if none match. A blank interactive category response means known empty membership, not unknown coding. Never treat incomplete category coding as empty. `q` stops without discarding earlier completed judgments. Each valid judgment triggers an atomic file replacement; invalid entries leave the last saved state unchanged. Use a single writer; no concurrent edits or guarantees against storage failure. The selected `target` plan is the hypothesis being prioritized by the heuristic, not necessarily the plan containing the suggested record.

The default portfolio policy is `estimated_winner`; `estimated_effort` is also available. A pair uses `disagreement` order only; it does not inherit the R18 speed results. Session initialization requires exactly the fully adjudicated incumbent, with no pre-existing extra labels. For already partially disclosed input, the original v1 `audit_packet.py`/`workflow.py` remain available. Plans and settings are frozen on start. To change them or correct a judgment, start a new documented session from the corrected incumbent; do not overwrite an old evidence record. A terminal decision is not permission to discard collected evidence. HOLD can persist after all new records are classified if the bounded-error model still prevents a certificate.

## Verification and limits

`verify_session.py` independently checks the genesis digest, ordered event chain, initial-plus-disclosed input binding, final v1 arithmetic, and that the session did not continue beyond a terminal decision. `verify-order` also reconstructs each recommendation using only earlier disclosed labels. Store trusted genesis and latest head separately, and pass `--expected-genesis` / `--expected-head` to the verifier for comparison. A coherent rewrite or truncation can have valid internal hashes; the external anchors are needed to detect it. These hashes do not authenticate the reviewer, source, time, or correctness of human classifications.

Strict CSV row lengths and duplicate JSON settings keys are now rejected. R25 was shown to accept two malformed inputs (surplus CSV field, repeated settings key). Both are fixed. The v1 decision functions are unchanged. The tool assumes correct record identity, consistent eligibility, complete declared category judgments and a frozen finite candidate universe. It neither verifies retrieval completeness nor certifies a world-literature gap. It does not generate keywords. Equal-list portfolios use the exact R18 policy; Boolean pair contracts retain their previous exact bounds.

## Research reproduction (full package only)

`python run_all.py --inputs inputs --out new_run` replays the frozen R14/R18/R19 archives and the original R25 tool. The archive inputs are preserved unchanged. Expected outputs: 1,968 paths, 128,509 exact ordered recommendations (including target indices), 2,309 independent intermediate arithmetic checks, 1,968 independently verified final sessions. The synthetic/archived session tests and malformed-input regression tests run separately. The cost benefits in R18/R20 remain the archived empirical results, not new R26 observations. The full package contains the unchanged R25 research manuscript package, and the separate standalone tool contains only synthetic examples. Source redistribution rights should be checked before publication. No human users were recruited.
