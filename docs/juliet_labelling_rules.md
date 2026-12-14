# Juliet labelling rules (S10)

Applied automatically by `codeverdict/data/juliet_labeller.py`.

| Condition | Label |
|---|---|
| Alert in a **bad** function AND alert CWE matches the test case | 1 (real) |
| Alert in a **good** function AND alert CWE matches the test case | 0 (false) |
| CWE does not match, no enclosing function, `main`/helpers, non-test-case file | left out |

- **Bad/good:** from the real function name (before masking), part after the last `__`;
  contains `bad` -> bad, contains `good` -> good (e.g. `..._bad`, `badSink`, `good1`, `goodG2B`).
- **CWE match:** the Juliet folder CWE is mapped to the accepted CodeQL CWE tags in
  `configs/juliet_cwe_map.yaml` (filled from the tags in our real SARIF, 2026-12-04).
- **Why CWE match is required on both sides:** if mismatched alerts were kept only as
  "false" (good side), a verifier could learn "rule X is always false". Requiring a match
  on both sides avoids that bias. (The brief's wording labels every good-function alert 0;
  this is a deliberate, documented tightening.)
- **Kept per record:** Juliet folder CWE, test-case family (file name without flow
  number), flow number, file.
- **Known limitation:** labels are function-level. An alert in a bad function can point
  at a different line than Juliet's intended flaw and is still labelled real.
  A manual spot-check of 30 labels measures this.

  
## Spot-check (14 Dec 2026)
30 random labelled alerts (seed 1; `spot_check_cards_seed1.txt`) were read against the source.
- 29 labels correct, 1 debatable, 0 wrong. Sample: 26 real, 4 false.
- The debatable case (CWE476 `null_check_after_deref_12`, line 28) is the known
  function-level limitation: the alert is caused by the intended flaw (a needless NULL
  check on line 30) but points at a different line.
- Minor: for multi-line `typedef struct` definitions, the context shows only the closing line.