# Baseline results (Juliet test split)

| System | Kept alerts | Real kept | False kept | Precision | Function recall | Test-case recall |
|---|---|---|---|---|---|---|
| A: CodeQL alone | 528 | 416 | 112 | 0.7879 | 0.1486 | 0.2395 |
| C: CodeQL + classical verifier (raw score >= 0.5) | 323 | 323 | 0 | 1.0 | 0.1167 | 0.1881 |

Classical verifier: **rf** (chosen by validation AUROC: logreg 0.8908, rf 0.9001).
On test alerts at 0.5: precision 1.0, recall 0.7764, F1 0.8742, AUROC 0.9038 (n=528, real=416).

Caveat: Juliet is synthetic and easy; these numbers say little about real code.
Commit: caa4afa. Seed 42. Definitions: docs/METRICS.md.
