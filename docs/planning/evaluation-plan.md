# Evaluation plan

**Status: planned.** No evaluation harness exists; current tests check correctness of code, not quality of results. This plan keeps the discipline of [ADR-0005](../adr/0005-held-out-world-evaluation-protocol.md) and applies it to public data ([ADR-0007](../adr/0007-real-world-data-first-and-agent-experiment-in-milestone-3.md)).

## Two kinds of evidence

| | Real historical backtesting | Controlled synthetic evaluation |
|---|---|---|
| Data | Selected public dataset, replayed week by week as of each run time | Generated scenarios with sealed ground truth |
| Can show | Behavior on real structure and noise: coverage, rejection and no-baseline rates, how often weeks are flagged, faithfulness, run stability | Whether injected events are detected, retrieved, sized, and attributed correctly |
| Cannot show | Whether an explanation is true, unless the data verifies it | Whether real businesses behave like the generator |

Results from the two are reported separately and never pooled. A flagged week in real data is not a confirmed anomaly.

## Dimensions

Detection, evidence retrieval, magnitude, uncertainty handling, faithfulness, and recommendations. Each is reported with counts; there is no composite score. Detection is scored over all branch-weeks, investigation separately, with results per scenario category. How each applies to real data without labels is to be defined in Milestone 4.

## Human review

A written rubric scores clarity, uncertainty handling, faithfulness, recommendation proportionality, and usefulness of insufficient-evidence reports. An LLM judge is secondary and calibrated against human scores. There is one human reviewer, so no independent human validation is claimed.

## Pipeline against agent

Both run on the same cases, produce the same evidence package form, and pass the same validator. Also record steps, cost, failures, and variation between repeated agent runs.

```mermaid
flowchart LR
    CASES["Cases: real weeks and synthetic scenarios"] -.-> FIX["Fixed pipeline"]
    CASES -.-> AGT["LangGraph agent"]
    FIX -.-> SC["Scorecard with counts"]
    AGT -.-> SC
    GT["Sealed ground truth, synthetic only"] -.-> SC
    HUM["Human rubric"] -.-> SC
```

## Independent evaluation protocol

1. Set aside a time-based held-out period before profiling or tuning on its values.
2. Freeze the dataset version and preprocessing rules.
3. Develop and tune only on earlier data and development fixtures.
4. Freeze thresholds, criteria, and code version; record hashes.
5. Run once.
6. Report all results, failures included.
7. The period is then **consumed** for that system version. A later independent claim needs new unseen data.

Protection is procedural: neither development tooling nor AI coding assistants read held-out values before the frozen run.

**Open:** how long the period is; how to check the files' validity without seeing held-out values; whether a held-out synthetic world is also built.

## Execution provenance

Every run and result records: dataset and snapshot (or world, seed, and generator configuration), adapter and preprocessing versions, code version, analytics and threshold versions, as-of time, and model and provider where an LLM was involved.
