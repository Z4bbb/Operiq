# Technology stack

Listing a technology here does not mean it is in use.

| Technology | Responsibility and reason | Status |
|---|---|---|
| Python | Core backend and data processing | **Implemented.** 3.10 or later; standard library only so far |
| Pandas | Transforming and profiling real datasets, where the standard library becomes awkward | **Planned**, Milestone 1. Not used yet |
| PostgreSQL | Structured operational data with constraints and referential integrity; chosen for that, not for speed | **In progress.** Schema and loader written, never run against PostgreSQL |
| Docker | Reproducible local database and, later, deployment | **In progress.** A Compose file exists and has never been started |
| DeepSeek | Grounded narration and structured output; agent reasoning | **Planned**, Milestone 3 |
| LangGraph | Stateful, controlled agent investigation | **Planned**, Milestone 3 |
| Scikit-learn | ML experiments, kept only if they measurably beat the baseline on held-out data | **Deferred** |
| FastAPI | Backend API, once something needs to call it | **Deferred** |
| React and TypeScript | Frontend, starting as a read-only report viewer | **Deferred** |
| n8n | Scheduled workflows, triggers, and notifications | **Deferred** |

The deferral triggers are in [ADR-0006](../adr/0006-weekly-batch-mvp-with-deferred-stack.md). No other technology is added without a clear architectural reason.

## Dependencies

Declared in `pyproject.toml`; there is no lock file.

| Dependency | Needed for |
|---|---|
| `tzdata` | Time zones on Windows CPython, which has no system time zone database |
| `psycopg` (optional, `db`) | PostgreSQL loader and its live tests |
| `pytest` (optional, `dev`) | Alternative test runner; tests also run with `unittest` |

No linter or type checker is configured.
