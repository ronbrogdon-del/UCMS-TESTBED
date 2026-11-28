# Blind test results: Stage 1 precursor gate (protocol Section 2C, Amendment 1)

Scored 28 November 2026, after the readings (READINGS_LOCK.md) and gate times were locked and before the sealed file was opened. Sealed file `builder_sealed.zip` SHA-256 aaea8535…f032ae; key inside matches DRAW_RECORD.md (1fbe54c8…0124a1); its index names the locked inputs package (754014906b57…).

Scripts: `src/gate_times.py` (frozen Stage 1 rule file applied to SHIFT_z), `src/baselines.py` (frozen, thresholds `baseline_thresholds.json`), `src/score_blind.py`.

## Confirmatory checks

| Check | Pass rule | Result | Outcome |
|---|---|---|---|
| Gate opens, strain inputs | at least 152 of 160 | 160 of 160 | PASS |
| Gate stays shut, control inputs | at most 1 of 40 opens | 0 of 40 | PASS |
| Gate before first plant runback | every strain input of every scenario with a runback | 100 of 100 (10 scenarios); lead 14.6–25.5 h, median 17.4 h | PASS |
| Q1: gate before B0 operator alarm | at least 95% of strain inputs where B0 sounds | 160 of 160 (100%); median lead 11.1 h | PASS |

## Q2: gate against conventional statistical detectors (paired by input)

| Detector | Gate earlier | Ties | Median (detector − gate) | False alarms on 40 controls (detector / gate) | Adds detection value? |
|---|---|---|---|---|---|
| B1 level alarm | 16 of 160 (10%) | 112 | 0 min | 0 / 0 | No |
| B2 rate alarm | 147 of 160 (92%) | 12 | +20 min | 0 / 0 | Yes |
| B3 Hotelling T² | 0 of 160 (0%) | 0 | −55 min | 0 / 0 | No |

Rule (pre-registered): the gate adds detection value over a detector only if it is earlier in more than half of strain inputs with no more false gates. The gate matches the simple level alarm (B1) almost exactly, beats the rate alarm (B2), and is consistently later than the multivariate alarm (B3), as tuning had indicated.

## Not scored here

Exploratory items (Tier A break check, DRIFT) are not scored in this record; their rules were not part of the frozen rule file. Gate opened 0.4–5.8 h after strain onset (median 2.3 h); no gate before onset. Per-scenario detail: `score_by_scenario.csv`; per-input: `score_by_input.csv`.

## Caveats

- Synthetic case (Texas7k, GasTranSim), one seam, slow-onset scenarios only.
- The build was started by the engine operator (BUILD_NOTE.md); the draw is reproducible from public values.
- The measurement notebook's engine-fingerprint printout (Cell 2) was not photographed; operator reports are stamped v1.1.0.
