# R37H-C4: source-lineage and adjudication gate (diagnostic only)

The original author-created verifier is included without any data rows or exception exports. It requires the original authorized R37-H Colab ZIP (SHA-256 `4faa2a277913225de17fc91316b3620cc22907d163ebe5c50814b09b8549ec92`); the archive is private and is not distributed. Public MDE workbook locator: https://zenodo.org/records/21332243, MD5 `935b460614e5d6a44e966e736a89c838`. The script verifies the ZIP member hashes and workbook MD5, parses the source workbook in Python's standard library, and creates a **local** receipt containing exception rows; never commit that receipt or source records. This is conditional on authorized inputs; the standalone public workbook is not equivalent to the required ZIP.

Historical C4 QA: 34 source-specific assertions and 12 negative-path tests passed. Source-observed counts: 3,431 database rows, 184 first-stage IC1 occurrences/183 distinct normalized titles; 181 second-stage titles. Stage2 IC and Final Analysis each contain 96 titles but intersect on 95. Fifteen ACM-only second-stage titles carry an IEEE source value; six do in Final Analysis. These are diagnostic provenance discrepancies, not allegations or corrected labels. Source identity and adjudication, fixed original-vs-revised universe, and certificate efficacy remain HOLD/NOT RUN. No manuscript promotion, independent human validation or EEG result. Do not infer final decisions from source codes or infer identity solely from title. The original verifier is source-specific, not a general data-admission tool.

```sh
python extensions/r37h/source_lineage_certifier.py /path/to/authorized/source.zip --output ../r37h-local-receipt.json
```
