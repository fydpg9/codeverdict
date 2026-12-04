# Metric definitions (System A, mid defence)

All numbers are computed on the Juliet **test** families only (`split == "test"`),
families assigned by `experiments/make_splits.py` (seed 42, 60/20/20, stratified by
class and by "family has a false alert"). Universe = every Juliet test-case file of
CWE-121/122/416/476 that CodeQL 2.27.6 extracted (from each database's src.zip).

- **Alert precision (System A)** = real alerts / (real + false alerts).
  Only labelled alerts count (left-out alerts are excluded, see juliet_labelling_rules.md).
- **Function-level recall (System A)** = bad functions that contain at least one real
  alert / all bad functions in the test families. A bad function is any function whose
  name (part after the last `__`) contains `bad`, found with universal-ctags.
- **Test-case-level recall** (extra) = test cases (family + flow number) with at least
  one real alert / test cases with at least one bad function. Reported because Juliet
  splits some test cases into a `bad()` wrapper and a `badSink()`, which makes the
  function-level number stricter.
- Counts are always reported next to ratios.