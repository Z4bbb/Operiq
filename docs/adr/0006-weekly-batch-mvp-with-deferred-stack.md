# The MVP is a weekly batch pipeline with a CLI; most of the planned stack is deferred

> **Amended by [ADR-0007](0007-real-world-data-first-and-agent-experiment-in-milestone-3.md):** public datasets are ingested, and the LangGraph experiment is scheduled. The other deferrals still apply.

The MVP is a scheduled weekly batch pipeline built as reusable Python modules with a command-line interface, not a continuously monitoring service. It uses Python and Pandas, PostgreSQL, the DeepSeek API, and Docker. FastAPI, scikit-learn, LangGraph, React and TypeScript, and n8n are deferred until each has a concrete reason to exist. PostgreSQL is chosen for relational modeling, constraints, and referential integrity, not for performance.

## Deferred, and what would justify it

- **FastAPI**: a real consumer, such as a frontend or an integration.
- **scikit-learn**: a model that measurably beats the statistical baseline on a held-out world.
- **LangGraph**: the agent experiment (see ADR-0001).
- **React and TypeScript**: validated analytics; a read-only report viewer is the likely first step.
- **n8n**: notification routing or approval flows that a plain scheduler cannot cover.

## Consequences

- The primary deliverable is a reproducible pipeline with stored evidence packages, validated reports, and an evaluation scorecard, not a dashboard.
- Upward deviations are detected and reported but not investigated, because both investigation paths explain shortfalls.
- Out of scope: real data ingestion, operational recommendations, and continuous monitoring.
- The target is retailers whose systems already record the data contract. Operiq as scoped does not serve the smallest retailers.
