# Operiq

*From operational signals to intelligent action.*

## Overview

Operiq is an AI-powered Business Operations Intelligence Platform. It is intended to monitor business data, detect unusual operational patterns, investigate potential problems with AI agents, and produce evidence-based insights and recommendations for decision-makers.

## Initial Use Case: Retail Operations

The first focus is retail operations, for example:

- Monitoring sales, inventory, and fulfillment signals
- Detecting anomalies such as unexpected sales drops or stock irregularities
- Investigating likely causes using available evidence
- Presenting findings and recommended actions to decision-makers

## Planned Technology Stack

| Area | Technology |
|---|---|
| Backend | Python, FastAPI |
| AI orchestration | LangGraph |
| LLM | DeepSeek API |
| Data processing | Pandas |
| Machine learning | Scikit-learn |
| Database | PostgreSQL |
| Frontend | React, TypeScript |
| Automation | n8n |
| Deployment | Docker |

These are planned technologies; none are installed or implemented yet.

## Objectives

- Detect operational anomalies using deterministic analytics and traditional ML.
- Use AI agents to investigate anomalies and explain them in context.
- Keep findings grounded in evidence, separating facts, hypotheses, and recommendations.
- Build a maintainable, modular, and well-tested platform.

## Project Structure

```text
backend/    Backend service (planned)
frontend/   Web interface (planned)
data/       raw/, processed/, synthetic/ datasets
docs/       product/, architecture/, adr/, learning/, agents/
tests/      Automated tests
scripts/    Utility scripts
```

## Status

**Initial setup.** The project directory and foundational files exist. No application functionality has been implemented yet.
