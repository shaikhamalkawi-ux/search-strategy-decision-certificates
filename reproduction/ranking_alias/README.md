# R14 ranking context and R20 identifier sensitivity

This source-only candidate rebuilds the six equal-total-budget ranking orders for 26 SYNERGY v1 reviews (R14), then the post-hoc DOI/PMID alias diagnostic and stricter-exclusion sensitivity on the frozen 15-review external panel (R20). It uses unchanged scientific definitions from the original R14 notebook, the original identifier normalization, and the previously verified fixed-portfolio implementation. Only output digest commitments are bundled, not historical record identities or ranked traces.

From the repository root, use Python 3.13.5:

```sh
python -m pip install -r reproduction/primary/requirements.txt pandas==2.2.3
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python reproduction/ranking_alias/run_ranking_alias.py --fixture-only
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python reproduction/ranking_alias/run_ranking_alias.py --download --out /path/to/new-private-output
```

The publisher route restores the exact 177 registered source members in the 18 original wrappers. The `--raw` option uses an existing directory containing those exact wrappers instead; `--cache` can reuse checksum-addressed members. The output directory must be new. All output stays local; do not upload raw files, source text, ranked identities or traces as public workflow artifacts.

The historical reference lock records five R14 CSV tables (16,378 cells), two exact canonical JSON trace sets (390 warm and 156 cold trajectories), 15 alias diagnostic rows, 2,160 R20 sensitivity rows, 96 summary rows and two JSON reports. CSV row order and non-fractional values are exact; named fractional columns are quantized to 11 decimal places (not byte-identical floating-point serialization). Reference locks are taken directly from the protected R14/R20 archives. The adapter checks the unmodified R19 primary rows and summary before comparing the R20 sensitivity. It recomputes the eight affected reviews and uses freshly regenerated primary results for unchanged reviews.

The local synthetic ranking fixture and alias normalization checks passed. A fresh full source run also passed on 6 December 2026 ([run 47686569128](https://github.com/shaikhamalkawi-ux/search-strategy-decision-certificates/actions/runs/47686569128)): all frozen ranking and alias commitments passed; 19 extra aliases (zero positives) were removed in the sensitivity only. See `tests/ranking_alias_online_QA.json` for the recorded result. This is retrospective reproduction, not a new cohort, global search-recall certificate, human-time study, or proof of complete bibliographic independence.
