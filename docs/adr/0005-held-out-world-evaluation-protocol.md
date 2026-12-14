# Evaluation uses a frozen held-out world that is run once and then consumed

> **Amended by [ADR-0007](0007-real-world-data-first-and-agent-experiment-in-milestone-3.md):** the independent evaluation uses a time-based held-out period of a public dataset. The freeze, run-once, and reporting rules below still apply.

Operiq is evaluated against two synthetic worlds built on meaningfully different assumptions, not merely different seeds. The held-out world and its ground truth are generated and frozen after the data contract, schema, and generator structure stabilize and before any tuning, stored outside the working tree, with hashes recorded. Thresholds and criteria are frozen, the held-out evaluation runs once, and results are reported honestly, failures included. We chose this because the generator and the system share one author, so evaluating on data built from the same assumptions would measure recovery of our own generator, not generalization.

## Consequences

- After the run, the world is consumed for that system version. A later version needing an independent claim requires a freshly built world with different assumptions. There is no reserve world.
- A later change to the contract, schema, or generator that makes the frozen world incompatible invalidates it; the replacement is documented and the independence claim is not retained.
- Protection is procedural, not technical. Neither development tooling nor AI coding assistants may read the held-out data or ground truth before the frozen evaluation.
- Results are a multi-dimensional scorecard with counts and no composite score. Detection is evaluated over all branch-weeks and investigation separately, with per-scenario-category results.
- The primary human review is by a single reviewer, a recorded limitation. Independent human validation is not claimed unless a second reviewer scores a subset.
