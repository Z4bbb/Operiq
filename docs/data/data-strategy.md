# Data strategy

Public real-world datasets are the primary application data source ([ADR-0007](../adr/0007-real-world-data-first-and-agent-experiment-in-milestone-3.md)). **None has been selected or inspected yet.** Everything that runs today uses synthetic data.

## Synthetic data is reserved for

- Unit and integration tests.
- Edge cases.
- Controlled scenarios with known ground truth.
- Isolated evaluation fixtures.
- Scenarios that public data cannot adequately evaluate.

## Keeping them apart

- A dataset is entirely synthetic or entirely real. Records of the two are never combined.
- Reports and evidence packages state which kind they used.
- Simulated evidence is never presented as observed business evidence.
- Values an adapter derives or assumes are marked as such, so they are not read as source facts.

The current code enforces only the synthetic side: it rejects any dataset not marked synthetic. Admitting real data is Milestone 1 work.

## Selecting a dataset

Every candidate is checked against these, from its actual files, not its description alone:

| Criterion | Question |
|---|---|
| License | Is this use permitted, including publishing results and derived data? |
| Attribution | What credit is required? |
| Authenticity | Who collected it, how, and is it real transaction data or simulated? |
| Schema and granularity | Are there branch identifiers, timestamps, quantities, and prices? |
| History | At least 17 complete weeks per branch (16 before the monitored week), more for a held-out period |
| Quality | Gaps, duplicates, negative values, unexplained changes in format |
| Operational relevance | Does it support the net sales question? |
| Availability | Can someone else obtain the same version later? |

Do not assume a dataset has returns, inventory movements, supplier orders, or deliveries until the files show it.

## Questions a real dataset will raise

The [data contract](data-contract.md) expects things public data often lacks: offsets on timestamps, a source recording time, ingestion batches, and coverage declarations. Each needs an explicit, recorded rule for how an adapter supplies it, or a documented contract change. Currency and tax treatment are also unresolved. None of this is decided, and the contract is unchanged until a dataset has been inspected.

The held-out time period must be set aside before values in it are profiled or used for tuning ([evaluation plan](../planning/evaluation-plan.md)).
