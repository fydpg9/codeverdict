# CodeVerdict results dashboard

Interactive view of the results on the Juliet test split, with light and dark themes.

## Run

From the repository root:

```bash
pip install -r dashboard/requirements.txt
python dashboard/export_scores.py      # once, and after retraining the verifier
streamlit run dashboard/app.py
```

The theme is read from `.streamlit/config.toml` in the repository root, so start the app from there.

## Where the numbers come from

| Data | Source | Updates |
|---|---|---|
| System A, per class | `results/system_a.json` | after `experiments/run_baseline.py` |
| System C, per class | `results/system_c.json` | after `experiments/run_verifier.py` |
| Model selection, test metrics, feature importances | `results/classical_verifier.json` | after `experiments/run_verifier.py` |
| ECE, Brier score, reliability bins | `results/calibration_raw.json` | after `experiments/run_calibration_check.py` |
| Per-alert scores, per-rule analysis, split counts, threshold and alert explorers | `dashboard/data/alert_scores.csv` | after `dashboard/export_scores.py` or the **Rescore alerts** button |
| Facts no script writes (hand check, test plan, clean-clone record, roadmap) | `dashboard/data/summary.json` | edited by hand |

The app reloads a file automatically when it changes; **Reload results** in that dialog forces it, and **Rescore alerts** reruns the export.
**Data sources** at the top of every page lists each file with its commit and modification time.
**Run all tests now** on the Tests page runs `pytest -q` and shows the live result.

## Alert reports

The **Alert reports** page finds every `alerts.json` written by `codeverdict scan` under the repository
(newest first, skipping `data/`, `results/`, `tests/` and virtual environments) and shows its alerts, decisions,
scores, human-review reasons and code, plus the HTML report from the same folder. A report can also be uploaded.

If a result file is missing, the matching numbers fall back to `summary.json` and the file is marked
`fallback` in the Data sources list.
