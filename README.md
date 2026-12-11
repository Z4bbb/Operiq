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
backend/    Pipeline modules (planned)
frontend/   Report viewer (deferred)
data/       raw/, processed/, synthetic/ datasets
docs/       product/, architecture/, adr/, learning/, agents/
tests/      Automated tests
scripts/    Utility scripts
```

## Status

**Planning and specification.** The product direction, architecture decisions, and data contract are documented. No application code has been implemented yet; the first milestone is a thin end-to-end slice (a small synthetic dataset, the schema, the detector, and a template report for one scenario).
