# Reproducing the gas–electric seam blind test

Ronald L. Brogdon, Upstream Coherence Measurement Stratum (UCMS)
ORCID: https://orcid.org/0009-0009-0507-2971 · measurement@coherencemanagement.org

Every step below runs from public material in this repository, except the SCFL measurement itself (step 5). Each step checks its inputs against a SHA-256 fingerprint committed before the step was first run.

| Step | What | How | Check |
|---|---|---|---|
| 1. Testbed | Convert Texas7k, 136-hour spin-up, rerun tuning case T03 | `notebooks/GES_Replicate_Testbed.ipynb` in Colab (about 12 h on 2 cores); nothing to download | Ends `REPLICATION PASSED`; our run: `records/replication/` |
| 2. Draw | Regenerate the sealed scenarios from drand round 6679406 | `python3 -I src/blind_draw.py e4aa2bb1e615096bd8f1c072612fd37870d819665ffe5c387763db119aea06b5 <out_dir>` | Key SHA-256 `1fbe54c8…0124a1` (`records/blind/DRAW_RECORD.md`) |
| 3. Build | 17 simulations, 200 coded inputs | `notebooks/GES_Blind1_Build.ipynb` on a 32-vCPU machine (about 3 h) | Inputs `inputs/SCFL_blind1_inputs.zip`, SHA-256 `754014906b57…` (`records/blind/INPUTS_LOCK.md`) |
| 4. Alarms | Conventional comparison alarms B0–B3 | `unzip -q inputs/SCFL_blind1_inputs.zip -d blind1` then `python3 -I src/baselines.py evaluate 6 records/blind/baseline_thresholds.json blind1/inputs > alarms.csv` | `records/blind/results/baseline_alarms.csv` |
| 5. Measure | SCFL engine v1.1.0 and the Stage 1 rule | `SCFL_Blind1_Run.ipynb` (written by step 3). **Needs the engine and rule file from UCMS under license;** fingerprints in `records/blind/FREEZE.md` | Readings `records/blind/READINGS_LOCK.md`; gate times `records/blind/blind1_gate_times.csv` |
| 6. Score | Join gate times, alarms and simulator records with the key | `src/score_blind.py` | `records/blind/results/RESULTS.md` |

Steps 1–4 and 6 can be checked independently. Step 6 can be rerun from the published gate times without the engine.

Tools: GasTranSim.jl commit `4a21da84e7cb94e3e6ef2b12cbe1d05810d49525`, Julia 1.13.4, packages pinned in `env/Manifest.toml`, repository tag `blind-test-amend-1` for the frozen scripts.
