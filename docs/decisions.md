# Decisions log

## 2026-12-04: Final weakness classes
Buffer overflow (CWE-121/122), NULL pointer dereference (CWE-476), use-after-free (CWE-416).
Divide-by-zero (CWE-369) dropped: CodeQL 2.27.6 security-extended gave 6 alerts on Juliet
CWE-369 s01+s02, none from a divide-by-zero rule (all cpp/missing-check-scanf).
Counts (security-extended): 476 = 18 (283 with 4 extra NULL queries), 416 = 105,
121 s01 = 156, 122 s01 = 121.


## 2026-12-04: System A query set
System A = CodeQL 2.27.6 `cpp-security-extended` suite + 4 CodeQL NULL-dereference queries
(Critical/MissingNullTest, Critical/InconsistentNullnessTesting,
Likely Bugs/InconsistentCheckReturnNull, experimental/Likely Bugs/DerefNullResult),
applied to every Juliet database. Reason: the suite alone gave only 18 CWE-476 alerts.
Script: experiments/analyze_system_a.sh
