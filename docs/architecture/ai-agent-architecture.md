# AI and agent architecture

**Status: planned. No LLM or agent code exists.**

## Two separate uses of a model

| | Narrator | Investigation agent |
|---|---|---|
| Job | Explain a finished evidence package | Decide which evidence to gather next |
| Data access | None | Only through permitted tools |
| Computes figures | No | No; tools do |
| Role | Part of the pipeline | Experiment compared against the pipeline |

The agent is a real investigation experiment, not a chat interface. The fixed pipeline remains the architecture unless the agent demonstrably earns its place ([ADR-0001](../adr/0001-deterministic-investigation-with-llm-narration-only.md)).

## Rules

1. Deterministic analytics detect anomalies and compute every number.
2. Models never invent data and never query the database directly.
3. Every factual claim cites an evidence ID.
4. A deterministic validator checks claims, figures, and citations; failure falls back to the template.
5. Recommendations come only from the [closed catalog](../adr/0002-closed-recommendation-catalog-with-deterministic-eligibility.md).
6. The agent may select and sequence permitted tools. It cannot create actions.
7. Findings are marked confirmed, possible, or unsupported.
8. Consequential external actions need human approval.
9. One agent. No multi-agent design without demonstrated need.

## Proposed agent loop

The intent (retrieve evidence, follow leads, evaluate hypotheses, revise conclusions) is agreed. The graph below is a proposal to be designed in Milestone 3.

```mermaid
flowchart TD
    START["Flagged shortfall"] -.-> PLAN["Choose a hypothesis and a permitted tool"]
    PLAN -.-> TOOL["Tool: deterministic retrieval or calculation"]
    TOOL -.-> EV["Evidence items with IDs"]
    EV -.-> EVAL["Evaluate and revise hypotheses"]
    EVAL -.->|lead to follow and budget left| PLAN
    EVAL -.->|done or out of budget| PKG["Evidence package"]
    PKG -.-> NAR["Narrator"]
    NAR -.-> CHK["Validator"]
    CHK -.->|valid| OUT["Report"]
    CHK -.->|invalid| FALL["Template report"]
```

Using the same package and validator as the pipeline is what makes the two comparable.

## Open design questions

- The tool list and each tool's inputs, outputs, and evidence IDs.
- Step, time, and cost limits, and what is reported when they are reached.
- How hypotheses are represented and when one counts as refuted.
- How runs are made repeatable enough to compare, and how many repeats are scored.
- Narrator input and output schemas and the validator's exact checks.
- What happens when a tool fails.
