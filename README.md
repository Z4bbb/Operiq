# Operiq

*From operational signals to intelligent action.*

## Overview

Operiq is a Business Operations Intelligence project for retail. The MVP explains why a branch's weekly net sales deviated from expected performance. It detects the deviation with deterministic statistics, investigates it through a fixed pipeline that gathers evidence, stores a structured evidence package, and produces a report in which a language model only narrates that package. When the evidence cannot explain a deviation, the report says so.

It is a portfolio and learning project. It runs on labeled synthetic data and is evaluated against a held-out synthetic world with a multi-dimensional scorecard.

## Initial Use Case: Retail Operations

The first focus is one weekly question for multi-branch retailers whose systems already record sales, returns, inventory movements, and supplier orders: *why did this branch's net sales deviate from expectation last week?*

- A statistical baseline decides whether a deviation is worth investigating.
- Two deterministic investigation paths gather evidence: inventory availability (with supplier delays as supporting evidence) and abnormal returns.
- Lost-sales figures are estimates and are never forced to add up to the deviation. The report states what remains unexplained.
- The language model has no data access. Every claim in its narration cites an evidence item, and a validator checks it. A template report is the fallback.
- Recommendations come from a closed catalog of verification, investigation, and data-collection actions. They are not operational advice.

## Technology Scope

| Area | Technology | MVP |
|---|---|---|
| Language and data processing | Python, Pandas | Yes |
| Database | PostgreSQL | Yes |
| LLM | DeepSeek API (narration only) | Yes |
| Deployment | Docker | Yes |
| Backend API | FastAPI | Deferred until a real consumer exists |
| Machine learning | Scikit-learn | Deferred until a model beats the statistical baseline |
| Agent orchestration | LangGraph | Deferred to a separately evaluated agent experiment |
| Frontend | React, TypeScript | Deferred until the analytics are validated |
| Automation | n8n | Deferred |

None of these are installed or implemented yet. The MVP is a weekly batch pipeline with a command-line interface, not a continuously monitoring service.

## Objectives

- Detect weekly net sales deviations using deterministic analytics.
- Investigate them with a deterministic evidence pipeline, and let the LLM only narrate the stored evidence.
- Keep findings grounded in evidence, separating confirmed findings, possible explanations, and unsupported hypotheses.
- Evaluate honestly on a held-out synthetic world, reporting failures as well as successes.
- Treat an agentic investigation workflow as a separate experiment that must beat the fixed pipeline before it is adopted.
- Build a maintainable, modular, and well-tested system.

## Documentation

- `GLOSSARY.md`: the project's domain terms.
- `docs/adr/`: architecture decision records.
- `docs/product/discovery-summary.md`: what is decided, assumed, and deferred, and the specification order.
- `.scratch/data-contract-and-schema/spec.md`: the data contract and schema specification.

## Project Structure

```text
backend/operiq/      Pipeline: generator, conformance, netsales, detector, evidence, report, cli
backend/operiq/db/   PostgreSQL schema and loader (written, not yet run; see Milestone 1)
frontend/            Report viewer (deferred)
data/                raw/, processed/, synthetic/ datasets (generated files are git-ignored)
docs/                product/, architecture/, adr/, learning/, agents/
tests/               Automated tests (unittest-compatible; also run by pytest)
scripts/             Utility scripts
docker-compose.yml   Local PostgreSQL (not yet started)
```

## Status

**Milestone 1 implemented** (a thin end-to-end slice); Milestones 2 to 5 are not started.

### Milestone 1: what exists

`generate` builds a reproducible, labeled-synthetic dataset (two branches, 20 weeks, one injected net-sales shortfall in the last week of one branch; the other branch is a control) in nightly batches that each declare coverage through the previous day. `run` validates it against the sales-and-returns subset of the data contract, computes daily and weekly net sales, applies the ADR-0004 detector, and writes an evidence package (JSON, every figure traceable to source record IDs) and a deterministic template report. Ground truth is written to a separate directory and is never read by the pipeline. There is no LLM, no inventory or returns investigation, and no recommendation yet, so the report states *what* happened, not *why*.

### Coverage and as-of time

Each ingestion batch may declare, per branch, the business dates for which sales and returns are complete (Q-S9). `--as-of` selects the batches ingested by that instant, and only their declarations count. The report keeps three outcomes apart:

| Layer | Outcome when it fails | Meaning |
|---|---|---|
| Data readiness | `monitored_week_incomplete` | The week is not fully inside declared coverage. Nothing is computed; activity is unknown, not zero. |
| Statistical eligibility | `no_reliable_baseline` | The week is covered but there is too little complete history, or the past-error spread is unusable. |
| Finding | `within_expectation`, `downward_deviation`, `upward_deviation` | The week was assessed. |

Coverage may only grow. A batch that would shrink it is rejected as a whole, and its records and declarations stay listed in the conformance result. Which as-of instant a scheduled run should use is still undecided, so `--as-of` is always explicit.

```text
# from the repository root (Python 3.10+, standard library only for the core)
set PYTHONPATH=backend                      (PowerShell: $env:PYTHONPATH="backend")
python -m operiq generate --out data/synthetic/dev --truth-out data/synthetic/dev-truth
python -m operiq run --dataset data/synthetic/dev --branch B01 --as-of 2026-05-25T06:00:00Z --out data/processed/dev
python -m unittest discover -s tests -t tests
```

### Milestone 1: provisional choices and limits

These are not product decisions; each is the narrowest choice that unblocked implementation and is open to revision.

- Detector parameters are untuned placeholders: score multiple 3, materiality 5%, and the number of rolling-origin errors used (8). The ADR requires "at least 8"; using exactly 8 is a provisional choice. A spread of exactly zero is treated as "no reliable baseline".
- A record missing a required field is rejected (`missing required field`); an event outside declared coverage is accepted and flagged. Both are unresolved in the spec.
- Differing coverage declarations for one branch within a single batch are all rejected. The spec does not say how to order them.
- A coverage declaration is taken as the source's assertion. The contract does not say what to do when it covers dates after the batch's own ingestion time, or when records inside covered dates arrive late or were rejected: those days can be understated. Rejected batches are named in the report for that reason. The synthetic source itself declares a day complete the next night, although a few of its sales arrive later.
- A batch appended after a later-ingested one is rejected as out of sequence even for an earlier as-of run, so it appears in that run's rejections but none of its data is used.
- Not implemented: corrections (`replace`/`void`, rejected as unsupported), inventory movements, purchase orders, operating schedules, and the contract's other groups. Currency is one declared synthetic currency (`XTS`).
- The core uses only the standard library; Pandas is not used yet (the calculations are small, and installing it needs approval). The PostgreSQL schema and loader exist but have not been run against a database, because PostgreSQL is not installed here; their live tests are skipped unless `OPERIQ_TEST_DATABASE_URL` is set.
