# System design diagrams

Green = built and tested. Grey dashed = planned (not built yet).

## 1. Architecture

```mermaid
flowchart TD
  P[C/C++ project + build command] --> Q[CodeQL analysis<br/>System A query set]
  Q --> S[SARIF alerts]
  S --> PR[SARIF parser]
  PR --> CX[Context extraction<br/>enclosing function, definitions]
  CX --> MK[Masking of label-revealing words]
  MK --> V1[Classical verifier<br/>random forest / logistic regression]
  MK --> V2[CodeBERT verifier]
  MK --> V3[Local LLM verifier<br/>Qwen2.5-Coder 7B, 4-bit]
  Q -. functions without alerts .-> DS[Discovery scanner<br/>PrimeVul-trained]
  V1 --> D0[Decision at fixed threshold 0.5<br/>keep / dismiss / human_review]
  V1 -.-> CAL[Calibration layer<br/>raw score to probability]
  V2 --> CAL
  V3 --> CAL
  DS --> CAL
  CAL --> TR[Triage + risk ranking<br/>T_dismiss, T_keep]
  TR --> EX[Explanation with<br/>line-number check]
  D0 --> R[JSON + HTML report]
  EX --> R
  R --> UI[Dashboard / API]
  classDef built fill:#d4f4dd,stroke:#1a7f37,color:#000;
  classDef planned fill:#eeeeee,stroke:#888,stroke-dasharray:5 5,color:#555;
  class P,Q,S,PR,CX,MK,V1,D0,R built;
  class V2,V3,DS,CAL,TR,EX,UI planned;
```

## 2. Module diagram (arrows = "uses")

```mermaid
flowchart LR
  subgraph pkg[codeverdict package]
    cli[cli.py] --> pipe[pipeline.py]
    cli --> runner[analyzer/codeql_runner.py]
    cli --> clf[verifiers/classical.py]
    cli --> builder[report/builder.py]
    pipe --> parser[analyzer/sarif_parser.py]
    pipe --> ext[context/extractor.py]
    pipe --> mask[data/masking.py]
    pipe --> builder
    lab[data/juliet_labeller.py] --> ext
    ev[data/juliet_eval.py] --> lab
    ev --> ext
    spl[data/splits.py]
  end
  subgraph exp[experiments]
    sh[build_all_juliet.sh<br/>build_juliet_db.sh<br/>analyze_system_a.sh]
    prep[prepare_juliet.py] --> parser
    prep --> ext
    prep --> lab
    ms[make_splits.py] --> mask
    ms --> spl
    ms --> lab
    rb[run_baseline.py] --> ev
    rv[run_verifier.py] --> clf
    rv --> ev
  end
  sh --> SARIF[(SARIF files)]
  SARIF --> prep
```

## 3. Data flow of one alert in `codeverdict scan`

```mermaid
flowchart LR
  A[SARIF file] -->|parse_sarif| B[Alert record<br/>rule, CWE, file, line, trace]
  B -->|extract_context| C[+ function name, lines, code,<br/>definitions, trace lines]
  C -->|mask_record| D[+ masked code, message,<br/>definitions, trace]
  D -->|features| E[17 features<br/>rule + 16 numeric]
  E -->|ClassicalVerifier.score| F[Raw score 0..1]
  F -->|decide| G{Decision}
  G -->|score >= 0.5| K[keep]
  G -->|score < 0.5| X[dismiss]
  G -->|any failure| H[human_review]
  K --> R[alerts.json + report.html]
  X --> R
  H --> R
```

## 4. Alert record (fields that exist now, and planned ones)

```mermaid
classDiagram
  direction LR
  class Parsed {
    <<built>>
    str alert_id
    str project
    str rule
    list~int~ cwe
    float security_severity
    str message
    str file
    int line
    int end_line
    list trace
  }
  class Context {
    <<built>>
    bool context_ok
    str function_name
    int function_start
    int function_end
    str function_code
    dict definitions
    list~int~ trace_lines
  }
  class JulietLabel {
    <<built, Juliet only>>
    int juliet_cwe
    str family
    str flow
    str side
    int label
    str label_reason
    str split
  }
  class Masked {
    <<built>>
    str function_name_m
    str function_code_m
    str message_m
    dict definitions_m
    list trace_m
  }
  class ScanResult {
    <<built>>
    float score
    str decision
    str error
  }
  class Planned {
    <<planned>>
    float p_calibrated
    str triage_decision
    float risk_rank
    str explanation
    bool explanation_verified
  }
  Parsed --> Context : extract_context
  Context --> JulietLabel : label_alert
  Context --> Masked : mask_record
  Masked --> ScanResult : score + decide
  ScanResult ..> Planned : calibration, triage, explanation
```

## 5. Sequence of `codeverdict scan`

```mermaid
sequenceDiagram
  actor U as User
  participant CLI as cli.py
  participant CQ as codeql_runner
  participant PL as pipeline
  participant SP as sarif_parser
  participant CX as context extractor
  participant MK as masking
  participant V as ClassicalVerifier
  participant RB as report builder
  U->>CLI: codeverdict scan PROJECT --build "make" --out report/
  alt existing SARIF (--sarif, --src)
    Note over CLI: CodeQL step skipped
  else project folder
    CLI->>CQ: run_codeql(project, build, out/codeql)
    CQ-->>CLI: results.sarif
  end
  CLI->>V: load(model file)
  CLI->>PL: score_alerts(sarif, src, verifier)
  PL->>SP: parse_sarif(sarif)
  SP-->>PL: alerts
  loop every alert
    PL->>CX: extract_context(alert, src)
    CX-->>PL: record + function code
    PL->>MK: mask_record(record)
    MK-->>PL: masked fields
    alt context found
      PL->>V: score(record)
      V-->>PL: raw score (or error)
    else no enclosing function
      Note over PL: failure
    end
    PL->>RB: decide(score, failed)
    RB-->>PL: keep / dismiss / human_review
  end
  PL-->>CLI: records
  CLI->>RB: write_json, write_html
  CLI-->>U: counts + report paths
```