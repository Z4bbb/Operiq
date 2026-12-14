# Data quality and provenance

The rules come from the [data contract](data-contract.md). This page states what a run records today and what public data will add.

## Outcomes implemented

**Rejected** (kept in the result with batch, position, and reason):

- Records: unsupported type, missing field, unknown branch, ambiguous or invalid timestamp, invalid quantity or amount, no lines, duplicate line, identifier conflict, conflicting resend, unresolved reference, ambiguous or missing return link, invalid unlinked declaration.
- Coverage declarations: invalid, or differing declarations for one branch in one batch.
- Whole batches: out of sequence, coverage shrink, duplicate batch identifier, invalid batch timestamp.

**Flagged:** outside declared coverage. No other quality flag is implemented.

**Informational:** duplicate resend ignored; resubmission of a rejected record.

Missing data is never filled in. A date outside coverage is absent from the series.

## Provenance recorded today

| Item | Where |
|---|---|
| Batch and ingestion time of each record | Result; evidence package for monitored-week records |
| Snapshot identity (`dataset_id@last_batch`) | `EV-DATASET` |
| Hash of the as-of view of the input | `EV-DATASET` |
| Contract, package, and Operiq versions | Evidence package |
| Analytics configuration and its version | `EV-DETECTION` |
| Coverage declarations used | `EV-COVERAGE` |
| Generator seed and settings | Generator manifest, kept away from the pipeline |

**Not yet recorded:** the code version (commit) and, once an LLM is used, model and provider. Both belong to execution provenance.

## Added requirements for public data (planned)

- Record source URL, license, attribution, retrieval date, and file checksums.
- Keep the raw files unchanged; transformations produce new files.
- Version each dataset adapter and record its version in every run.
- Mark every derived or assumed field, with the rule used.
- Report what was dropped or rejected, with counts.
- Publish a profile of the dataset's quality problems with the results.
