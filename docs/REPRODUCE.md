# Reproducing the results

Goal: from a fresh clone, regenerate every number in `results/` with the same values.
Machine, tool and package versions: `docs/environment.txt`, `requirements-lock.txt`.

## 1. Setup
Follow **Install** in README.md. Check: `codeql --version` shows **2.27.6**,
`ctags --version` shows **Universal Ctags**, `pytest -q` passes.

## 2. Data
Put Juliet C/C++ 1.3 (NIST SARD test suite 112) so that this folder exists:
`data/raw/juliet/C/testcases/` (see DATA.md).

## 3. Commands (in order, from the repo root, venv active)
| Step | Command | Time (approx.) | Output |
|---|---|---|---|
| 1 Build + analyze databases | `experiments/build_all_juliet.sh` | 30-60 min | `~/db/juliet_*` (or `$CODEVERDICT_DB`) |
| 2 System A query set | `experiments/analyze_system_a.sh` | 20-40 min | `data/processed/sarif_A/*.sarif` |
| 3 Parse + context + labels | `python experiments/prepare_juliet.py` | < 1 min | `data/processed/juliet_alerts_v1.jsonl` |
| 4 Masking + splits | `python experiments/make_splits.py` | < 1 min | `data/processed/juliet_alerts.parquet`, `splits_v1.json`, `juliet_universe.json` |
| 5 System A | `python experiments/run_baseline.py` | < 1 min | `results/system_a.json` |
| 6 Verifier + System C | `python experiments/run_verifier.py` | < 1 min | `results/classical_verifier.json`, `system_c.json`, `baseline_v1.{json,md}`, model file |
| 6b Confidence check (raw scores) | `python experiments/run_calibration_check.py` | < 1 min | `results/calibration_raw.json`, `results/reliability_raw.png` |
| 7 Demo | `codeverdict scan --sarif ... --src ... --out report/` (README) | < 1 min | `report/alerts.json`, `report/report.html` |

If the databases are not in `~/db`, pass `--db-dir` to `make_splits.py`.

## 4. Expected outputs
- Step 3: **3,190** alerts; **2,862** labelled (2,118 real, 744 false); 328 left out
  (cwe_mismatch 280, not_bad_or_good_function 48).
- Step 4: universe **184** families, **12,174** files; labelled alerts per split:
  train 1,814, val 520, test 528. Checks: max splits per family = 1; masked fields
  containing bad/good/flaw/fix = 0.
- Step 5 and 6 (test split, all classes):

| System | Kept alerts | Real kept | False kept | Precision | Function recall | Test-case recall |
|---|---|---|---|---|---|---|
| A: CodeQL alone | 528 | 416 | 112 | 0.7879 | 0.1486 | 0.2395 |
| C: CodeQL + classical verifier (raw score >= 0.5) | 323 | 323 | 0 | 1.0 | 0.1167 | 0.1881 |

- Verifier choice: validation AUROC logistic regression 0.8908, random forest 0.9001 -> random forest.
  On test alerts at 0.5: precision 1.0, recall 0.7764, F1 0.8742, AUROC 0.9038.

- Step 6b (raw verifier scores, not calibrated): validation ECE 0.0859, Brier 0.1148;
  test ECE 0.0762, Brier 0.1049; about 48% of test scores are >= 0.99.

**Tolerance:** none expected. Same CodeQL version, same Juliet files and seed 42 should
give identical counts and ratios. Any difference must be explained before results are used.

## 5. Fixed settings
Random seed 42 (splits and verifiers). Split 60/20/20 by test-case family, stratified by
class and by "family has a false alert". Verifier threshold 0.5, fixed in advance.
Metric definitions: docs/METRICS.md.

## 6. Clean-clone test record
| Date | Commit | Same numbers? | Notes |
|---|---|---|---|
| 14 Dec 2026 | 00339da | yes: all 5 results files identical (commit hashes ignored) | fresh clone, venv and CodeQL databases rebuilt in ~/db_cc; T-13 passed |