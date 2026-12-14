# System architecture

A weekly batch pipeline built as Python modules with a command line. Deterministic code computes every figure; language models only explain or choose among permitted steps.

## Data flow

Solid boxes exist in the code. Dashed boxes are planned.

```mermaid
flowchart TD
    PUB["Public dataset"] -.-> ADP["Dataset adapter"]
    GEN["Synthetic generator"] --> DS["Dataset: header and ingestion batches"]
    ADP -.-> DS
    DS --> VAL["Contract validation, as of a given time"]
    VAL --> NET["Net sales per branch and day"]
    NET --> DET["Deviation detector"]
    DET -.-> INV["Investigation paths"]
    INV -.-> REC["Recommendation eligibility"]
    DET --> EVP["Evidence package"]
    INV -.-> EVP
    REC -.-> EVP
    EVP --> TPL["Template report"]
    EVP -.-> NAR["LLM narrator"]
    NAR -.-> CHK["Validator"]
    CHK -.->|valid| REP["Narrated report"]
    CHK -.->|invalid or unavailable| TPL
    VAL -.-> PG[("PostgreSQL")]

    classDef planned stroke-dasharray: 5 5
    class PUB,ADP,INV,REC,NAR,CHK,REP,PG planned
```

PostgreSQL code is written but unverified and is not part of the command-line run.

## Components

| Component | Module (`backend/operiq/`) | Responsibility | Status |
|---|---|---|---|
| Command line | `cli.py` | `generate` and `run` | Implemented |
| Generator | `generator.py` | Reproducible synthetic data and separate ground truth | Implemented, one scenario |
| Dataset files | `dataset_io.py` | Read, write, and hash datasets | Implemented |
| Time rules | `timeutil.py` | Instants, business dates, weeks | Implemented |
| Validation | `conformance.py` | Accept, reject, flag; effective coverage | In progress |
| Net sales | `netsales.py` | Sales minus refunds by recording date | Implemented |
| Detector | `detector.py` | Baseline, spread, bias, classification | Implemented |
| Evidence | `evidence.py` | Stable-ID package of everything computed | In progress |
| Report | `report.py` | Template report from the package only | Implemented |
| Orchestration | `pipeline.py` | One run for one branch and week | Implemented |
| Persistence | `db/` | PostgreSQL schema, load, read | In progress (unverified) |

## The deterministic investigation pipeline

1. **Readiness.** Is the monitored week fully inside declared coverage? If not, stop: `monitored_week_incomplete`.
2. **Eligibility.** Is there enough complete history and a usable spread? If not: `no_reliable_baseline`.
3. **Detection.** Expected net sales is the sum of each weekday's median over the previous eight weeks. The deviation is divided by the scaled MAD of past errors. Both a score threshold and a materiality threshold must be exceeded. Bias is reported and never applied.
4. **Investigation (planned).** For a downward deviation only: inventory availability, with supplier delays as supporting evidence, and abnormal returns. Each path reports `runnable`, `runnable with reduced evidence`, or `not runnable`, and produces its own estimate. Estimates are not added up to match the gap.
5. **Recommendations (planned).** Deterministic rules mark which catalog actions are eligible.
6. **Evidence package.** Stored independently of any report.

## Narration and validation (planned, Milestone 3)

The narrator (DeepSeek) receives only the evidence package and returns structured output in which every claim cites an evidence ID. The validator checks that each figure and citation matches the package and that recommendations are eligible. On any failure, or if the model is unavailable, the template report is used.

The agent experiment is described in [AI and agent architecture](ai-agent-architecture.md); scoring in the [evaluation plan](../planning/evaluation-plan.md).
