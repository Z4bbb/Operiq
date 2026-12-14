# Goals and objectives

## Current objectives

**Project.** Build a credible operational intelligence platform that runs end to end, reproducibly, and reports honestly. When solving the problem well conflicts with showing off engineering, solving the problem well wins.

**Engineering and learning.**

| Area | What the project should demonstrate |
|---|---|
| Data engineering | Dataset adapters, a canonical model, validation, provenance, PostgreSQL |
| Analytics | Robust baselines, anomaly detection, stated uncertainty |
| AI engineering | Grounded narration, structured output, validation, fallback |
| Agentic workflows | A stateful investigation with controlled tools, compared against a fixed pipeline |
| Problem-solving | Scoping from a business question and saying what cannot be concluded |

**Product.** Answer one business question well, in a form a non-developer could read and check.

## Success criteria

These were agreed during discovery and still apply:

1. The pipeline runs end to end and reproducibly.
2. Every scorecard dimension is reported with counts.
3. Thresholds are frozen before the final held-out run.
4. Held-out results are reported honestly, failures included.
5. Automated tests pass.
6. Limitations are documented.

Success does not depend on reaching any metric target, and no targets have been set.

## Long-term ambitions

Not current commitments:

- Validate the problem and the reports with real businesses.
- Run a pilot on a business's own data.
- Automate recurring monitoring and notification.
- Grow into a production product if pilot evidence justifies it.
