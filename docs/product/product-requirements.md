# Product requirements

Status values: **Implemented** (exists and verified), **In progress** (partial or unverified), **Planned**, **Deferred**. Details of data behavior are in the [data contract](../data/data-contract.md); open defects are in the [roadmap](../planning/roadmap.md#known-issues).

## Functional

| ID | Requirement | Status | Milestone |
|---|---|---|---|
| FR-1 | Ingest a selected public dataset through a dataset adapter, keeping provenance | Planned | 1 |
| FR-2 | Validate data against the contract and report every rejected item with its reason | In progress | 1 |
| FR-3 | Compute daily and weekly net sales per branch | Implemented | 1 |
| FR-4 | Classify a week against a trailing-median baseline, or decline to | Implemented | 1 |
| FR-5 | Evaluate data as of a given instant | Implemented | 1 |
| FR-6 | Persist conformed data in PostgreSQL | In progress | 1 |
| FR-7 | Investigate inventory availability and abnormal returns where the data allows | Planned | 2 |
| FR-8 | Offer recommendations from a closed catalog | Planned | 2 |
| FR-9 | Narrate the evidence package with an LLM, with a template fallback | Template only | 3 |
| FR-10 | Investigate with a LangGraph agent using controlled tools | Planned | 3 |
| FR-11 | Score detection and investigation in a reproducible harness | Planned | 4 |
| FR-12 | Serve an API and a web interface | Deferred | None |
| FR-13 | Schedule runs and send notifications | Deferred | None |

## System behaviors

- A date outside declared coverage is unknown, never zero.
- An incomplete week is not assessed (`monitored_week_incomplete`).
- A covered week without enough history has `no_reliable_baseline`. At least 16 complete weeks are needed before the monitored week.
- A deviation needs both the score threshold and the materiality threshold.
- Upward deviations are reported and not investigated.
- Records are immutable; a later batch never changes what an earlier as-of run used.
- A path that lacks data is `not investigated`, never `nothing found`.

## Evidence and traceability

| Requirement | Status |
|---|---|
| Every number in a report comes from the stored evidence package | Implemented |
| Every factual claim cites an evidence ID | Implemented at section level |
| Every figure traces to source record IDs | In progress: monitored-week days only |
| Confirmed findings, possible explanations, and unsupported hypotheses are separated | Planned |
| Lost sales are labeled estimates and never forced to reconcile with the gap | Planned |
| The unexplained remainder and missing evidence are stated | Planned |

## AI and agent behavior (all planned)

- The narrator receives only the evidence package. It has no database access and computes nothing.
- A deterministic validator checks claims, figures, and citations. Invalid or unavailable output falls back to the template report.
- An agent may choose and order permitted tools. It cannot invent data, tools, or recommendation types.
- One agent. More agents require a demonstrated need.
- Consequential external actions require human approval. No external actions exist today.

## Recommendation constraints (planned)

- Only catalog actions: verification, investigation, and data collection. No pricing, staffing, promotion, or supplier decisions.
- Eligibility is decided by deterministic rules. The LLM may select, order, and explain eligible actions only.
- Strength matches the evidence: confirmed findings may trigger specific verification, possible explanations only investigation, insufficient evidence only data collection.

## Nonfunctional, for this stage

| Requirement | Status |
|---|---|
| Deterministic: same data, configuration, and as-of give identical output | Implemented |
| Data is labeled as synthetic or real and never mixed | In progress: synthetic only is accepted |
| Automated tests accompany functionality | Implemented |
| No secrets in the repository | Implemented |
| Execution provenance recorded for every run | In progress: code version is missing |
| Runs on a developer machine without paid services (LLM excepted) | Implemented for current code |

No performance, availability, or scale targets have been set.
