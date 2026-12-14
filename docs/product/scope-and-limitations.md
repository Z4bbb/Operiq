# Scope and limitations

## Current scope

The five [milestones](../planning/roadmap.md): a weekly batch pipeline with a command line, one business question, public data supported by synthetic fixtures, grounded narration, and one controlled agent experiment.

## Excluded from current scope

- Ingestion from a business's own systems.
- Operational recommendations (prices, staffing, promotions, supplier changes).
- Continuous or real-time monitoring.
- A web interface or API.
- Multi-agent systems.
- Multi-tenancy, authentication, and production infrastructure.
- Branch transfers, fractional quantities, stock locations, split shifts, and overnight operation.

## Known limitations of the design

- The baseline does not handle holidays, promotions, seasonality, or trend shifts.
- Detection thresholds are provisional and untuned.
- Coverage is the source's assertion. Data missing inside covered dates counts as no activity.
- Phantom inventory cannot be detected. Lost-sales estimates assume uniform demand within a day and ignore substitution.
- Undeclared closures look like days without demand.
- Held-out protection is procedural, not technical.
- One human reviewer; no independent human validation is claimed.
- Public data rarely verifies why an anomaly happened.

Implementation defects are tracked separately in the [roadmap](../planning/roadmap.md#known-issues).

## Deferred

| Item | Revisit when |
|---|---|
| FastAPI | A real consumer exists |
| React and TypeScript | The analytics are validated |
| n8n | Notification or approval flows outgrow a plain scheduler |
| Scikit-learn models | A model measurably beats the baseline on held-out data |
| Operational recommendations | New data, constraints, and evaluation support them |
| Product capabilities | See [future enhancements](../planning/future-enhancements.md) |

## Before a real-business pilot

Operiq is not production-ready. At minimum a pilot would need:

1. The target user and problem confirmed with that business.
2. An agreement on data access, handling, retention, and what may be sent to an external LLM.
3. An adapter for the business's exports, with real currency, tax, and time zone handling.
4. Corrections (`replace` and `void`), which the contract defines and the code does not implement.
5. A verified database deployment with backups.
6. Access control and an audit trail appropriate to the pilot.
7. Thresholds re-evaluated on the business's history.
8. A way to run on a schedule and notice when a run fails.
