# Roadmap and milestones

Five milestones, each depending on the one before. Status as of 2026-12-14, verified against commit `ec3bacc`.

| Milestone | Status |
|---|---|
| 1. Real-world Data Foundation | **In progress.** Analytics exist on synthetic data; no public data work yet |
| 2. Business Investigation Engine | Planned |
| 3. AI and Agentic Integration | Planned |
| 4. Evaluation and Experimentation | Planned |
| 5. Independent Evaluation | Planned |

The "complete when" criteria below are derived from each milestone's scope and have not been separately agreed. The overall [success criteria](../product/goals-and-objectives.md#success-criteria) were agreed separately; no numeric targets exist.

## Milestone 1: Real-world Data Foundation

**Depends on:** nothing.

| Work | Status |
|---|---|
| Inspect and select public datasets | Planned |
| Verify licenses, provenance, documentation, suitability | Planned |
| Profile source data and assess quality | Planned |
| Ingestion and validation | In progress: synthetic data only |
| Canonical models based on actual source structures | In progress: built from the contract, not yet from a real source |
| Dataset adapters and provenance tracking | Planned (run provenance partly exists) |
| Deterministic analytics and anomaly detection | Implemented |

**Already in place** from the first vertical slice: synthetic generator, validation of sales and returns, coverage and as-of handling, net sales, detector, evidence package, template report, command line, and tests.

**Complete when:** a dataset is selected and catalogued with verified license and provenance; its adapter produces validated canonical data reproducibly; real and synthetic data cannot mix and outputs label which was used; detection runs on it; the known issues marked "before Milestone 2" are resolved or explicitly accepted; PostgreSQL persistence has run against a real database.

## Milestone 2: Business Investigation Engine

**Depends on:** Milestone 1, since the data decides which investigations are possible.

- Investigative capabilities supported by the selected dataset.
- Retrieval of relevant business evidence.
- Investigation of possible explanations for detected anomalies.
- Structured evidence packages.
- Recommendations from the closed catalog, gated by evidence.
- Explicit uncertainty and missing evidence.

The designed paths are [inventory availability and abnormal returns](../architecture/system-architecture.md#the-deterministic-investigation-pipeline). A path the public data cannot support is developed and tested on synthetic fixtures and reported `not investigated` on real data.

**Complete when:** the available paths produce cited evidence packages with independent estimates, an unexplained remainder, and eligible recommendations; insufficient evidence is a tested outcome.

## Milestone 3: AI and Agentic Integration

**Depends on:** a stable evidence package from Milestone 2.

- DeepSeek narration with structured output.
- Validation of LLM claims against the evidence package.
- Deterministic fallback reporting.
- A LangGraph investigation workflow.
- Controlled agent tools for retrieving evidence, following leads, evaluating hypotheses, and revising conclusions.
- Comparison of fixed and agentic investigation.

This milestone is more than adding a generated summary. See [AI and agent architecture](../architecture/ai-agent-architecture.md).

**Complete when:** narration passes validation or falls back; the agent runs through permitted tools only and produces the same kind of package; both investigations can be run on the same cases.

## Milestone 4: Evaluation and Experimentation

**Depends on:** Milestones 2 and 3.

- Reproducible evaluation harness.
- Scores for detection, evidence retrieval, magnitude, uncertainty, faithfulness, and recommendations.
- Deterministic investigation against the LangGraph agent.
- Backtesting on real historical data.
- Synthetic fixtures with known ground truth.
- Execution provenance.

**Complete when:** every dimension is reported with counts, per the [evaluation plan](evaluation-plan.md), and development-period results are recorded.

## Milestone 5: Independent Evaluation

**Depends on:** Milestone 4. The held-out period itself is set aside much earlier, in Milestone 1.

- Freeze the dataset version and preprocessing rules.
- Establish a time-based held-out period.
- Freeze thresholds and criteria before final testing.
- Run the final evaluation once.
- Report results, limitations, and failures honestly.

**Complete when:** the frozen run has been executed and its report published with its limitations.

## Known issues

Re-checked on 2026-12-14. "Before M2" means it should be resolved or explicitly accepted before Milestone 2 starts.

| # | Issue | When |
|---|---|---|
| 1 | Coverage reaching past its batch's ingestion time is accepted and can produce a false shortfall | Before M2; needs a decision |
| 2 | Return refund and link sit on the header and point to a sale, not on lines pointing to a sale line | Before M2 |
| 3 | Conflicting identifiers in one batch keep the first record instead of rejecting both | Before M2 |
| 4 | Over-returns and product mismatches are not flagged | Before M2 |
| 5 | A list-valued reference or branch crashes validation | Before M2 |
| 6 | Only synthetic data in `XTS` is accepted, and outputs are always labeled synthetic | Before any public data |
| 7 | Batch identifiers and branch identifiers are used in file paths unchecked | Before any public data |
| 8 | PostgreSQL schema and loader never run against PostgreSQL | Before M1 completes |
| 9 | Baseline and past-error figures trace to dates and counts, not record IDs | Before M2 |
| 10 | No product records or categories; no late-recording or late-ingestion notes; no original sale date on `predates dataset` returns | Before M2 (categories) |
| 11 | No path readiness statuses | With M2 |
| 12 | Tests fail on Windows Python without `tzdata` (seen on 3.11 and 3.13) | Environment setup |
| 13 | Data missing inside covered dates, for example from a rejected batch, counts as no sales | Limitation; review with real data |

**Resolved in `ec3bacc`:** incomplete weeks counted as zero sales, and rejected batches missing from the report.

## Next step

Finish the Milestone 1 correctness issues, starting with 1 to 5, then select a dataset.
