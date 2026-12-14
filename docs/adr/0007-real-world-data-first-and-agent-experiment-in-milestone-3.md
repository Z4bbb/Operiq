# Public data is the primary data source; the agent experiment is scheduled

Operiq is a portfolio project first, with a path to a real product. Its primary application data is now real public datasets, and the LangGraph investigation experiment is scheduled in Milestone 3 instead of being left for after the MVP. The guiding principle is: build for a real operational problem, demonstrate it with public data, and validate it with businesses before scaling it. Synthetic data remains necessary for tests, edge cases, and scenarios with known causes, because public data usually carries no verified explanation for an anomaly.

Recorded 2026-12-14 from the developer's documentation brief. No dataset has been selected, and the data contract is unchanged.

## What changes

| Earlier decision | Now |
|---|---|
| Synthetic data is the only data source (discovery summary) | Public datasets are primary; synthetic data is for controlled testing and evaluation |
| "Real data ingestion" is out of scope (ADR-0006) | Ingesting public datasets through dataset adapters is in scope; ingestion from a business's own systems stays out of scope |
| LangGraph waits for an agent experiment with no date (ADR-0001, ADR-0006) | The experiment is part of Milestones 3 and 4 |
| Independent evaluation runs on a held-out synthetic world (ADR-0005) | It runs on a time-based held-out period of the selected public dataset |
| Milestones as listed in the discovery summary | The five milestones in `docs/planning/roadmap.md` |

## What stays

- The fixed deterministic pipeline is the architecture unless the agent demonstrably earns its place (ADR-0001). The narrator has no data access.
- The closed recommendation catalog (ADR-0002), independent estimates with an unexplained remainder (ADR-0003), and the trailing-median baseline (ADR-0004).
- The evaluation discipline of ADR-0005: freeze thresholds and criteria before the final run, protect held-out data procedurally, run once, treat the result as consumed, report a scorecard with counts, and record the single-reviewer limitation.
- The deferred stack and its triggers for FastAPI, scikit-learn, React and TypeScript, and n8n (ADR-0006).

## Consequences

- A public dataset may not support both investigation paths, returns, or the 16 weeks of history that detection needs. A path without its data is reported as `not investigated`.
- The Milestone 1 code accepts only datasets marked synthetic, in one synthetic currency. That has to change before any public data can enter, and synthetic and real records must never share a dataset.
- The held-out period must be set aside before anyone profiles or tunes on its values. How to do that is open.
- Whether a held-out synthetic world is also built for scenarios that the public data cannot cover is open.
