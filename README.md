# Operiq

*From operational signals to intelligent action.*

Operiq is an AI-powered Business Operations Intelligence Platform. It aims to help operations teams notice when performance deviates meaningfully, investigate why using the available data, and act on findings they can trace to evidence. It says so when the evidence cannot explain a deviation.

The first question it addresses, for multi-branch retailers: **why did this branch's net sales deviate from expectation last week?**

It is a **portfolio project first, with a genuine path toward a real product**. The target user and problem are working assumptions that have not been validated with any business. It is not production-ready.

> Build for a real operational problem. Demonstrate it with public data. Validate it with businesses before scaling it.

## Where it stands

A thin vertical slice works on **synthetic** data: it validates sales and returns, decides whether a week deviated, and writes an evidence package and a template report. It states *what* happened, not yet *why*. There is no LLM, agent, investigation, recommendation, or public dataset. Known correctness issues remain open.

| Milestone | Status |
|---|---|
| 1. Real-world Data Foundation | In progress |
| 2. Business Investigation Engine | Planned |
| 3. AI and Agentic Integration | Planned |
| 4. Evaluation and Experimentation | Planned |
| 5. Independent Evaluation | Planned |

Details and open defects: [roadmap](docs/planning/roadmap.md).

## Capabilities

| Capability | Status |
|---|---|
| Contract validation with record-level rejection reasons | In progress |
| Coverage-aware, as-of net sales and weekly deviation detection | Implemented (synthetic data) |
| Traceable evidence package and template report | In progress |
| Inventory and returns investigation, recommendations | Planned |
| Grounded LLM narration and a controlled investigation agent | Planned |
| API, web interface, scheduled notifications | Deferred |

## Technology

| Technology | Role | Status |
|---|---|---|
| Python | Backend and data processing | Implemented |
| PostgreSQL, Docker | Storage, reproducible environment | In progress (never run) |
| Pandas | Data transformation | Planned |
| DeepSeek, LangGraph | Grounded narration, agent investigation | Planned |
| Scikit-learn, FastAPI, React and TypeScript, n8n | ML experiments, API, frontend, automation | Deferred |

Reasons for each: [technology stack](docs/architecture/technology-stack.md).

## Running it

Requires Python 3.10 or later. The core uses only the standard library, except that Windows installs of CPython need the `tzdata` package for time zones (`python -m pip install tzdata`; declared in `pyproject.toml`).

From the repository root, in PowerShell:

```powershell
$env:PYTHONPATH="backend"
python -m operiq generate --out data/synthetic/dev --truth-out data/synthetic/dev-truth
python -m operiq run --dataset data/synthetic/dev --branch B01 --as-of 2026-05-25T06:00:00Z --out data/processed/dev
python -m unittest discover -s tests -t tests
```

In bash, replace the first line with `export PYTHONPATH=backend`.

`generate` builds a labeled synthetic dataset: two branches, 20 weeks, nightly batches, and one injected shortfall in the last week of branch B01. `run` writes `<branch>_<week>.evidence.json` and `.report.md`; the command above should report `downward_deviation`. Two tests need PostgreSQL and are skipped unless `OPERIQ_TEST_DATABASE_URL` is set.

### How a run treats time and missing data

`--as-of` selects the batches ingested by that instant, and only their coverage declarations count. An uncovered week is `monitored_week_incomplete`; a covered week with too little history is `no_reliable_baseline`; otherwise the week is `within_expectation`, `downward_deviation`, or `upward_deviation`.

### Provisional choices

Not product decisions; each is open to revision.

- Score multiple 3, materiality 5% (also used as the bias warning level), and exactly 8 past errors are untuned. A zero spread or non-positive expectation gives no reliable baseline.
- A record missing a required field is rejected; an event outside coverage is accepted and flagged.
- Differing coverage declarations for one branch in one batch are all rejected.
- A batch appended after a later-ingested one is out of sequence even for an earlier as-of run.
- The synthetic source declares a day complete the next night, although a few sales arrive later.

## Documentation

| Topic | Documents |
|---|---|
| Product | [Overview](docs/product/project-overview.md), [problem](docs/product/problem-statement.md), [goals](docs/product/goals-and-objectives.md), [requirements](docs/product/product-requirements.md), [scope and limitations](docs/product/scope-and-limitations.md) |
| Data | [Strategy](docs/data/data-strategy.md), [catalog](docs/data/dataset-catalog.md), [contract](docs/data/data-contract.md), [quality and provenance](docs/data/data-quality-and-provenance.md) |
| Architecture | [System](docs/architecture/system-architecture.md), [AI and agents](docs/architecture/ai-agent-architecture.md), [technology](docs/architecture/technology-stack.md), [security and reliability](docs/architecture/security-and-reliability.md) |
| Planning | [Roadmap](docs/planning/roadmap.md), [evaluation plan](docs/planning/evaluation-plan.md), [future enhancements](docs/planning/future-enhancements.md) |
| Decisions and terms | [ADRs](docs/adr/), [glossary](GLOSSARY.md), [discovery record](docs/product/discovery-summary.md) |

## Layout

```text
backend/operiq/      Pipeline modules and command line
backend/operiq/db/   PostgreSQL schema and loader (never run)
tests/               unittest suite
docs/                product, data, architecture, planning, adr, agents
data/                Local datasets (git-ignored, not in a fresh clone)
docker-compose.yml   Local PostgreSQL (never started)
```
