# Blind inputs lock (28 November 2026)

Committed before any SCFL measurement of the blind inputs (protocol Section 2C).

- Package: `SCFL_blind1_inputs.zip`, built 28 Nov 2026 by `notebooks/GES_Blind1_Build.ipynb` on Colab Enterprise (n2-standard-32); see BUILD_NOTE.md
- SHA-256: **754014906b577c9b83f319ba1cfe0ad6c766bcdac12bebd4c2e63c0210d42f03**
- Contents: 200 folders `inputs/INPUT_<code>` (series.csv, series_manifest.csv, scan_config.json) and `inputs/PROVENANCE.json`; 433 rows (36 h at 5 min) per input; no missing values; folder codes match the sealed key (SHA-256 1fbe54c8…0124a1); no scenario details in any manifest, config or provenance file
- The measurement notebook `SCFL_Blind1_Run.ipynb` checks this fingerprint before running the engine.
- Scenario details and simulator records are in `builder_sealed.zip`, held unopened by the key holder until the readings are returned.

An earlier opening of the measurement notebook on 28 Nov 2026 produced empty output files (no inputs present); nothing was measured.
