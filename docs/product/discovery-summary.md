# Product discovery summary

> **Historical record.** Parts were later changed by [ADR-0007](../adr/0007-real-world-data-first-and-agent-experiment-in-milestone-3.md): public data is now primary, the milestones were redefined, and the agent experiment is scheduled. Current direction: [project overview](project-overview.md) and [roadmap](../planning/roadmap.md).

Output of the product discovery session. It keeps three statuses apart: **Decided** (accepted by the developer), **Assumed** (believed but unvalidated), and **Deferred** (intentionally left for the spec or later). Terms are defined in `GLOSSARY.md`; consequential decisions and their rationale are in `docs/adr/`. This is not a specification.

## Decided

**Purpose.** Operiq is a portfolio and learning project with product realism, built on labeled synthetic data. When solving the problem well conflicts with showing off engineering, solving the problem well wins.

**Core question.** "Why did Branch X's net sales deviate from expected performance during the previous week?" Two investigation paths: inventory availability (supplier delays as supporting evidence) and abnormal returns. The system must be able to conclude that evidence is insufficient, and every finding must be traceable to data.

**Target and data contract.** An operations manager at a multi-branch retailer whose systems already record sales and returns (with returns tied to original sales), timestamped inventory movements (supplier receipts are movements), and purchase orders with expected delivery dates. The contract reports each branch's complete-week history, and detection applies the 16-week requirement (ADR-0004). Operiq as scoped does not serve retailers without this data. The full contract is in `.scratch/data-contract-and-schema/spec.md`.

**Detection.** See ADR-0004. Upward deviations are detected and reported without investigation (ADR-0006).

**Investigation.** See ADR-0001 and ADR-0003. Inventory path: the movement ledger is the source of truth; normal demand uses fully available days only; lost sales are prorated, estimated, and labeled as estimates. Returns path: weekly return totals are the detection series; returns count on the date recorded with the original sale date retained; breakdowns by product, category, reason, and original sale week; no causal claims.

**Recommendations.** See ADR-0002.

**Evaluation.** See ADR-0005. Scorecard dimensions: detection, evidence retrieval, magnitude, uncertainty handling, faithfulness, recommendations. A written human rubric scores clarity, uncertainty handling, faithfulness, recommendation proportionality, and usefulness of insufficient-evidence reports. An LLM judge is secondary and calibrated against human scores.

**Scope.** See ADR-0006. Milestones, each a thin end-to-end slice: (1) tiny generator, schema, detector, template report for one scenario; (2) both paths and the full evidence package; (3) narrator, validator, and fallback; (4) evaluation harness and development-world scorecard; (5) frozen thresholds, then a single held-out run.

**Definition of done.** The pipeline runs end to end and reproducibly; every scorecard dimension is reported with counts; thresholds were frozen before the held-out run; held-out results are reported honestly; automated tests pass; limitations are documented. Success does not depend on reaching any metric target.

**Execution provenance** is recorded for every run and evaluation result (see `GLOSSARY.md`).

## Assumed (unvalidated)

- Operations managers at such retailers find shortfalls late and spend significant time diagnosing them. No retail manager has been interviewed.
- Retailers with this data contract exist in useful numbers and can export it. The first question for any manager conversation is whether they have timestamped stock movements and supplier receipts.
- Operiq's advantage over a dashboard with alerts, a database chatbot, or an automated report is cross-evidence attribution with an explicit explained share and unexplained remainder, deterministic numbers, and honest "insufficient evidence". This is a hypothesis about value.
- The agent experiment will need data outside the contract (for example promotions, price changes, or events) for out-of-scope causes to be discoverable.

## Known limitations

- Holidays, promotions, seasonality, and trend shifts are not handled by the baseline.
- Single human reviewer; no claim of independent human validation.
- Held-out protection is procedural, not technical.
- Phantom inventory is undetectable; lost-sales estimates assume uniform intraday demand and ignore substitution.

## Deferred to the specification

- The data contract and schema are specified in `.scratch/data-contract-and-schema/spec.md` (decisions Q-S1 to Q-S12 and assumption decisions A1 to A6: time and weeks, records and corrections, batches, returns, inventory ledger, purchase orders, operating hours, coverage, path readiness, data-quality conditions). Its remaining unresolved items are listed there.
- Deviation multiplier, materiality percentage, and bias-warning threshold (set from development-world results).
- Fallbacks not yet chosen: zero or near-zero scaled MAD; fewer than eight eligible errors after exclusions; missing observations and the minimum per window; products with no fully available day; new branches and products; undefined bias percentage when expected net sales is zero or negative.
- Retail sector for the synthetic world, scenario counts, confidence-interval method, and generator realism checks.
- Evidence package schema, evidence IDs, provenance, and report layout; narrator input and output schemas; validator behavior; recommendation catalog entries and their conditions; the rubric.
- Module boundaries, run identity, retries and partial failures, CLI shape, and the scheduling mechanism.

## Deferred beyond the MVP

- The agent experiment and its design.
- Forecasting ML, if it beats the baseline on a held-out world.
- FastAPI, React and TypeScript, and n8n.
- Operational recommendations.

## Specification order

Each item depends on those above it.

1. **Data contract and schema.** Everything else reads from it, and the held-out world cannot be generated until it is stable.
2. **Synthetic world generator and scenarios.** Includes ground-truth format and the held-out freeze point (after items 1 and 2 stabilize, before any tuning).
3. **Detection.** Baseline, rolling-origin errors, trigger, bias warning, and the open fallbacks.
4. **Investigation paths.** Inventory availability and abnormal returns.
5. **Evidence package and report contract.** Including the validator and the template report.
6. **Recommendation catalog and eligibility rules.**
7. **Evaluation harness, scorecard, and rubric.**
8. **Run orchestration, provenance, CLI, and scheduling.**
