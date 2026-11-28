# Blind readings lock (28 November 2026)

Committed after the engine operator returned the readings and before the sealed key (`builder_sealed.zip`) is opened.

- `blind1_readings.zip` SHA-256 **762955821204b4db736464a539b9e84d4da7a6faa29f12e499eca4128224f429**
- `blind1_fingerprints.txt` SHA-256 **15d21dcd9ad5f7d4341bac54b98eaa965d4a48c3c726249436370e0d0757e016**
- Measured 28 Nov 2026 with `SCFL_Blind1_Run.ipynb` (free Colab) on the locked inputs (INPUTS_LOCK.md, 754014906b57…).
- Integrity: 1,400 output files, all matching the fingerprint list; 200 inputs, codes identical to the locked package; ingest verdict READY for all 200; engine output present for all 200; operator reports stamped v1.1.0.
- No scoring has been done. Gate times come from the private Stage 1 rule (fingerprint 5aabf3df…, FREEZE.md).

## Gate times (28 November 2026, before the key is opened)

- Stage 1 rule file supplied by UCMS; SHA-256 5aabf3df…92dd00, identical to FREEZE.md. Applied to `SHIFT_z` in each input's `operators_by_step.csv`, from hour 6.
- Result: `blind1_gate_times.csv` (one row per code; empty gate_time = gate stayed shut), SHA-256 cc5c65701d9926e6bd5089abce04dbdda8dc319012c3276605dc4c6e1d805b3c.
- 200 inputs: gate opened in 160, stayed shut in 40. Not yet scored against the key.
