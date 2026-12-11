# Operiq — Claude Code Instructions

## Project

Operiq is an AI-powered Business Operations Intelligence Platform ("From operational signals to intelligent action."). The MVP explains why a retail branch's weekly net sales deviated from expectation: it detects the deviation statistically, investigates it with a deterministic pipeline, and produces an evidence-based report that says so when the evidence is insufficient. It is a portfolio and learning project on labeled synthetic data. Current status: Milestone 1 (thin vertical slice) implemented; see README.md.

Read before working: `GLOSSARY.md` (use its terms), `docs/adr/` (decisions and rationale), `docs/product/discovery-summary.md` (decided vs assumed vs deferred, and the specification order), and `.scratch/data-contract-and-schema/spec.md` when working on data or schema.

## Technology scope (Milestone 1 core is standard-library only; nothing else installed yet)

- **MVP:** Python + Pandas, PostgreSQL, DeepSeek API, Docker. Weekly batch pipeline with a CLI.
- **Deferred** (only when its trigger in ADR-0006 is met): FastAPI, scikit-learn, LangGraph, React + TypeScript, n8n.
- **Out of MVP scope:** agent-based investigation (a separately evaluated experiment, see ADR-0001), operational recommendations, real data ingestion, continuous monitoring, any UI or API.

## Engineering principles

- Prioritize maintainability, modularity, reliability, and understandable implementations.
- Avoid unnecessary abstractions and premature complexity.
- Deterministic analytics compute every number, detection, and evidence breakdown. In the MVP the LLM only narrates a stored evidence package and selects from deterministically eligible recommendations. It never computes numbers, queries data, or invents recommendation types.
- Include tests and validation with any functionality you implement.

## Evidence and honesty

- Clearly distinguish verified facts, hypotheses, and recommendations.
- Never fabricate business metrics, data, or evidence. Synthetic data must be labeled as synthetic.
- Keep decided, assumed, and deferred items distinct. Do not turn an assumption or a deferred item into a requirement without discussing it first.
- Lost-sales figures are estimates, never observed revenue. Never force estimates to reconcile with the net sales gap.

## Working with the developer

- Inspect existing project context before making changes.
- Explain important technical decisions and help the developer understand the concepts being implemented.

## Restrictions

- Do not install dependencies, initialize frameworks, or modify the database without explicit approval.
- Do not read, open, or search the held-out world or its ground truth (stored outside the working tree; see ADR-0005) before the frozen evaluation. Protection is procedural, so this applies to you.

## Git workflow

- Stage, commit, and push meaningful completed updates and milestones to the configured remote.
- Write descriptive commit messages.
- Stage only the files intended for the change, by name. Preserve unrelated user changes and never commit secrets or local settings.
- Never force-push and never rewrite or reset existing history.
- Stop and report unexpected Git states, conflicts, or rejected pushes instead of resolving them silently.

## Agent skills

### Issue tracker

Issues are local markdown files under `.scratch/<feature>/`. See `docs/agents/issue-tracker.md`.

### Triage labels

Default five-label vocabulary (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`). See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: one `GLOSSARY.md` + `docs/adr/` at the repo root. See `docs/agents/domain.md`.
