# R35: portfolio efficiency boundary (separate supporting extension)

R32 remains the scientific baseline of the manuscript. R35 is not promoted into the manuscript or an independent validation cohort. The code uses the frozen Greedy and estimated-winner policies and shared-ledger alternation. The original source-only code is retained as `original_run_r35.py` (historical runner requiring an authorized private R31 folder). No private projection or record-level source is distributed here.

## Mathematical contribution
For two fixed lists, let M be the number of additions, d the known lost positives, p the observed positive additions and f the observed negative additions. The candidate's difference interval is [p-d, M-d-f]. With an incumbent safeguard, the optimum worst-case count regret is zero if p >= d and max(0,M-d-f) otherwise. Thus for integer nonnegative tolerance tau the stopping condition is p >= d or f >= M-d-tau. This holds under the full binary completion model and accurate linked labels.

The two disjoint four-record lists in `original_math_QA.json` have identical observable inputs and incumbent labels (0,0,0,1). Hidden additions (1,0,0,0) give G/W costs 1/2; (0,0,0,1) gives 3/1. An initially informed deterministic selector cannot always choose the faster of these two frozen policies. This is a specific indistinguishability counterexample, not a universal impossibility theorem.

For an isolated deterministic Greedy policy and an isolated deterministic winner policy, let C_G and C_W be their additional-judgment costs on one fixed label completion. Alternation checks a shared monotone certificate after each newly disclosed record; each requested label is cached but delivered to each policy only when requested. Each isolated policy therefore follows its standalone prefix. With Greedy-first and both costs positive, after 2 C_G - 1 or 2 C_W virtual steps one standalone prefix certifies, and the shared superset certifies. Hence C_H <= min(M, 2 C_G - 1, 2 C_W) <= min(M, 2 min(C_G,C_W)). If either cost is zero, shared cost is zero. The second example attains factor two for this specific schedule. Unit additional unique adjudications, not time, are counted; no bound for noisy labels or changing lists is established.

## Evidence and replay
The frozen private R35 result receipt records 1,176 retrospective settings (28 CLEF topics, three caps, seven subportfolios, two tolerances), 2,352 independent policy-stop and 2,352 shared-race checks, zero detected errors, 168 full-portfolio cost pairs matching R31, and 5,460 finite pair states, 38,220 threshold checks and 48 synthetic policy cases. These are computational checks, not independent observations. At tau=3 the aggregate G/W/size-selector/G-first/W-first counts were 17,120/8,813/8,684/11,017/10,943. G-first costs more than W; outside the largest shared-PMID component the size selector costs 45 versus G's 36. Selection by list size was motivated after CLEF outcomes were visible. No universal efficiency claim.

Public source-only adapter: first run the verified R31 workflow to rebuild local inputs and locked R31 results, then run the R35 adapter and synthetic verifier (do not use `python -O`):

```sh
python reproduction/clef/run_transfer.py --cache ../clef-cache --out ../clef-replay --download
python extensions/r35/check_math.py --out ../r35-math
python extensions/r35/run_r35.py --cache ../clef-cache --r31-results ../clef-replay --out ../r35-replay
```

The adapter changes only source admission/transport and the final output hash gate, using the existing pinned CLEF source adapter and checking all R31 output hashes before replay. Three scientific output hashes must match the original R35 archive. The original private replay was verified; fresh network replay of this public adapter is **not yet verified**. Keep caches and generated case-level outputs outside the repository. The aggregate summary and historical QA are author-created derived records. No private data, license grant, DOI or manuscript release is included.
