# Investigation is a deterministic pipeline; the LLM only narrates

The MVP investigation is a fixed pipeline that computes every number and evidence breakdown and stores them as an evidence package. The LLM receives only that package and writes the explanation. It has no database access, runs no queries, and every claim it makes must cite an evidence ID. We chose this over an agent that decides what to retrieve because the two investigation paths are known in advance, so an agent adds cost and unpredictability without a demonstrated benefit.

## Considered Options

- **Autonomous or LangGraph-orchestrated agent as the core design.** Rejected for the MVP: nothing yet shows it finds evidence the fixed pipeline misses, and it makes factual accuracy harder to guarantee. It remains in scope as a separately evaluated experiment against the same scenarios and ground truth, and the pipeline stays the architecture unless the agent demonstrably earns its place.

## Consequences

- The evidence package is stored independently of the rendered report. The LLM narrator, the template report fallback, the evaluation harness, and the agent experiment all consume the same package.
- A deterministic validator rejects narration whose numbers or citations do not match the package. If the LLM is unavailable or fails validation, a template report is produced instead.
- This replaces the earlier project framing that AI agents investigate anomalies.
