# Operiq — Claude Code Instructions

## Project

Operiq is an AI-powered Business Operations Intelligence Platform ("From operational signals to intelligent action."). The first problem: explain why a retail branch's weekly net sales deviated from expectation, with a statistical detection, a deterministic investigation, and an evidence-based report that says so when the evidence is insufficient. It is a portfolio project first, with a path to a real product; the target user and problem are unvalidated assumptions. Guiding principle: build for a real operational problem, demonstrate it with public data, validate it with businesses before scaling it.

Current status: Milestone 1 (Real-world Data Foundation) is in progress. A vertical slice runs on synthetic data; no public dataset has been selected. See `docs/planning/roadmap.md` for milestones and known issues.

Read before working: `GLOSSARY.md` (use its terms), `docs/adr/` (decisions and rationale; ADR-0007 amends 0005 and 0006), `docs/planning/roadmap.md`, and `.scratch/data-contract-and-schema/spec.md` when working on data or schema. `docs/product/discovery-summary.md` is the historical discovery record.

## Technology scope

The current shape is a weekly batch pipeline with a CLI.

- **In the roadmap:** Python (only the standard library so far), Pandas, PostgreSQL, Docker, DeepSeek API, LangGraph (Milestone 3).
- **Deferred** (only when its trigger in ADR-0006 is met): FastAPI, scikit-learn, React + TypeScript, n8n.
- **Out of current scope:** operational recommendations, ingestion from a business's own systems, continuous monitoring, any UI or API, multi-agent designs, multi-tenancy and production infrastructure.

## Data

- Public real-world datasets are the primary application data. Synthetic data is for tests, edge cases, known-ground-truth scenarios, and isolated evaluation fixtures.
- Never mix synthetic and real records, and never present simulated evidence as observed business evidence.
- Do not assume a dataset has returns, inventory, or supplier data until its files have been inspected.

## Engineering principles

- Prioritize maintainability, modularity, reliability, and understandable implementations.
- Avoid unnecessary abstractions and premature complexity.
- Deterministic analytics compute every number, detection, and evidence breakdown. The narrator LLM only narrates a stored evidence package and selects from deterministically eligible recommendations. It never computes numbers, queries data, or invents recommendation types.
- The investigation agent (Milestone 3) may select and sequence permitted tools only; it never queries the database directly or invents actions. The fixed pipeline remains the architecture unless the agent demonstrably earns its place (ADR-0001).
- A deterministic validator checks LLM claims, figures, and citations; invalid or unavailable output falls back to the template report.
- Consequential external actions require human approval.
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
- Do not read, open, or search held-out data or ground truth (ADR-0005, ADR-0007) before the frozen evaluation. This covers the time-based held-out period of a public dataset once designated. Protection is procedural, so this applies to you.

## Git workflow

- Stage and commit meaningful completed updates. **Never run `git push`**: the developer pushes manually. Give them the push command.
- Write descriptive commit messages.
- Stage only the files intended for the change, by name. Preserve unrelated user changes and never commit secrets or local settings.
- Never force-push and never rewrite, amend, or reset existing history.
- Stop and report unexpected Git states, conflicts, or a diverged remote instead of resolving them silently.

## Agent skills

### Issue tracker

Issues are local markdown files under `.scratch/<feature>/`. See `docs/agents/issue-tracker.md`.

### Triage labels

Default five-label vocabulary (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`). See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: one `GLOSSARY.md` + `docs/adr/` at the repo root. See `docs/agents/domain.md`.
