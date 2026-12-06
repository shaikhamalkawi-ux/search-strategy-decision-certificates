# 127 Keywords — R29 source restoration kit

**Status: tested offline reconstruction; author approval required before public release.** This kit does not distribute source article text, worksheets, ranked-record traces, private Drive identifiers or expiring signed download URLs. It contains stable publisher locators, digests and the non-payload structural bytes of 18 ZIP_STORED wrappers. It does not confer a license on other material or grant permission to publish this code.

## Restore the input files

Python 3.10+; standard library. The registered sources are the exact release members, not the latest versions. There are 132 SYNERGY v1.0 members, 45 SYNERGY+ v3.0 members, and five direct XLSX files. Three additional SR4CS v1 files are optional historical lineage only. Allow approximately 650 MB each for the verified cache and restored primary files, plus space for subsequent replay outputs.

```
python test_restore.py
python restore_sources.py --cache ./verified_cache --out ./raw --download
```

Without `--download`, the cache must already contain the exact member bytes in files named by their lowercase SHA-256. The script verifies byte count, SHA-256 and source-publisher checksum when available. It aborts on missing/changed bytes, uses an empty output directory, rebuilds each historical ZIP with the exact original hash, and emits a restoration report. It does not overwrite the originals or substitute a newer source. To retry a partial run, use a new empty output directory and retain the cache. Optional `--optional-lineage` retrieves the three SR4CS source files. The publisher retrieval mode uses only the registered HTTPS locators and verifies every downloaded file before admission; its live end-to-end network execution has not been tested in R29. The offline reconstruction was tested from previously acquired and verified publisher member bytes, and every reconstructed input was compared byte-for-byte against the preserved original.

The old R9 aggregate transport ZIP and the newer union wrapper used in the local R14 adapter are not claimed byte-identical. The 132 underlying members and three preserved split wrappers are exact. This kit alone does not reproduce the research: use the separately staged frozen evidence/code package. No new empirical results or public deposit are claimed.

## Source attribution and boundaries

See SOURCE_RIGHTS.md and source_registry.json. Licenses describe source records, not a legal determination about underlying third-party text. A public repository must separately clear author-owned code and derived data. Do not redistribute raw works, titles/abstracts or workbooks merely because repository metadata declares an open license. No actual code license or public DOI has been assigned.
