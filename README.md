# CodeVerdict

AI-assisted verification of CodeQL alerts on C/C++ code. CodeQL finds possible bugs;
CodeVerdict collects each alert's code context, scores it with a verifier, and decides
**keep / dismiss / human_review** (any failure goes to human review, never dismiss).

## Status
| Part | State |
|---|---|
| CodeQL pipeline on Juliet C/C++ 1.3, SARIF parser, context extractor | built |
| Automatic Juliet labels, masking, family-based splits | built |
| System A (CodeQL alone) and System C (CodeQL + classical verifier) on the test split | built |
| `codeverdict scan` CLI with JSON and HTML report | built |
| Calibration, CodeBERT and local-LLM verifiers, three-way triage thresholds, checked explanations, discovery scanner, dashboard, API, real-alert set | planned |

## Install (Ubuntu 22.04, also under WSL2 on Windows)
```bash
sudo apt install -y build-essential make gcc g++ git python3-venv zstd universal-ctags unzip
# CodeQL bundle 2.27.6 (linux64) from https://github.com/github/codeql-action/releases
mkdir -p ~/tools && tar --zstd -xf codeql-bundle-linux64.tar.zst -C ~/tools
echo 'export PATH="$HOME/tools/codeql:$PATH"' >> ~/.bashrc && source ~/.bashrc
git clone git@github.com:fydpg9/codeverdict.git && cd codeverdict
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
```
Exact versions used: `docs/environment.txt` and `requirements-lock.txt`.

## Data
Juliet C/C++ 1.3 goes in `data/raw/juliet/` (not committed). Details: [DATA.md](DATA.md).

## Run
```bash
# Fast: score an existing SARIF file
codeverdict scan --sarif data/processed/sarif_A/juliet_cwe476.sarif \
  --src data/raw/juliet/C/testcases/CWE476_NULL_Pointer_Dereference --out report/
# Full: run CodeQL on a project first (the build command must really compile it)
codeverdict scan path/to/project --build "make" --out report/
```
Outputs: `report/alerts.json` (one record per alert with score and decision) and
`report/report.html`. The verifier model is created by `experiments/run_verifier.py`.

## Reproduce the results
Step by step, with expected numbers: [docs/REPRODUCE.md](docs/REPRODUCE.md).
Metric definitions: [docs/METRICS.md](docs/METRICS.md). Decisions: [docs/decisions.md](docs/decisions.md).

## Layout
```
codeverdict/
  analyzer/      sarif_parser.py, codeql_runner.py
  context/       extractor.py
  data/          juliet_labeller.py, masking.py, splits.py, juliet_eval.py
  verifiers/     classical.py
  report/        builder.py
  pipeline.py, cli.py
experiments/     build_all_juliet.sh, analyze_system_a.sh, prepare_juliet.py,
                 make_splits.py, run_baseline.py, run_verifier.py, record_env.sh
configs/         juliet_cwe_map.yaml
results/         system_a.json, system_c.json, classical_verifier.json, baseline_v1.{json,md}
tests/           pytest unit and integration tests (T-01 ... T-12)
docs/            REPRODUCE.md, METRICS.md, decisions.md, juliet_labelling_rules.md
```