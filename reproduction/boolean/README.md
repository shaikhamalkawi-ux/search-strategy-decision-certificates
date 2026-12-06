# Source-only replay of the Boolean/category-preserving application

This is the R22 component of the adopted R32 manuscript and supplement, not a new study or a live database search. It reconstructs the exact R6 query libraries and matched R7B expansion comparisons from the original PV biodiversity-map and BDD mapping-study workbooks, then runs the unchanged R22 production and independent verification code. No precomputed record-level query tables are used as input. The result is compared to locked hashes, not merely to rounded summaries. R7B, not the separate unconstrained R7 experiment, is required here.

## Run

Use Python 3.13.5, NumPy 2.3.5 and openpyxl 3.1.5. Install the exact direct dependencies with `python -m pip install -r requirements.txt`. From this directory, run:

```sh
python run_boolean.py --download --out /path/to/new-private-output
```

Or supply an existing directory containing the five exact original workbooks:

```sh
python run_boolean.py --raw-dir /path/to/workbooks --out /path/to/new-private-output
```

The output directory must not exist. The source registry records publisher locators, exact SHA-256/size, and available publisher MD5 values. An acquisition-lock JSON is reconstructed from the source-only metadata (not private acquisition paths). The frozen scripts are copied unchanged into a fresh run directory. Output parity checks cover the four R6 dependencies, two R7B dependencies, and all 28 R22 result files (including the independent verification receipt). A mismatch is a failure, not permission to replace a source or expected hash. The R22 code verifies 52,600 contract endpoints and 52,600 error-sensitivity endpoints using the independent verifier. See `reference/output_lock.json` for byte-level reference commitments. A local successful run does not prove a fresh publisher download.

The independent verification concerns mathematical and computational consistency, not independent human eligibility coding. PV and BDD were development-exposed. BDD uses 147 exactly matched database reference title groups, not the 166-paper headline. All tests are retrospective, within the archived metadata pool and source-coded categories. The source query semantics are local. No claims of full search recall, live database replay, true research gaps, actual human-time savings, or universal superiority. See R32 supplement, Additional Boolean-query application, for the scientific assumptions and limitations.

## Data and code rights

Original sources: Lafitte et al., DOI `10.1186/s13750-023-00318-x`, additional files 2 and 4; Binamungu and Maro, DOI `10.5281/zenodo.7934235`, three workbooks. Rights declarations are recorded in `source/source_registry.json`; the source-level licences do not authorize arbitrary redistribution of publisher abstracts or third-party contents. Do not publish the downloaded workbooks, generated source crosswalks, record-level ledgers, or private outputs. This folder contains code, source locators and hashes only, together with verification metadata. The author's OSI-approved code licence remains pending. The whole-manuscript source-only reproduction gate remains open for other components.
