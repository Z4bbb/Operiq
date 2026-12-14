# Data contract and canonical model

The authoritative document is the [data contract specification](../../.scratch/data-contract-and-schema/spec.md) (decisions Q-S1 to Q-S12 and A1 to A6). This page is a map of it and of what the code implements. Where they differ, the specification is right and the code has a gap.

## The contract in brief

- A dataset is an ordered sequence of **ingestion batches**. Rejection is per record, with stated batch-level exceptions.
- Times are instants with offsets. Each branch has one time zone; weeks run Monday to Sunday in local dates.
- Records are immutable. Corrections are new records that `replace` or `void`.
- **Coverage** is declared in batches per branch and data group, may only grow, and is evaluated as of the run time.
- Data groups: sales and returns, inventory movements, purchase orders, plus operating schedules.
- Quality outcomes are rejected, flagged, or informational. Flags never change net sales.

It was written before real data became the primary source. Inspecting a dataset may show that it needs a new version; see [data strategy](data-strategy.md).

## Implemented subset (contract version `0.2.0-m1`)

| Contract area | Status |
|---|---|
| Dataset header, batches, batch ordering, as-of filtering | Implemented |
| Coverage for sales and returns | Implemented |
| Sales and returns transactions with lines | In progress: see gaps |
| Resend handling | In progress: see gaps |
| Products and categories | Planned |
| Corrections | Planned |
| Inventory movements, purchase orders, schedules | Planned |
| Path readiness statuses | Planned |

## Canonical structures in the code

On disk (`dataset_io.py`):

```text
<dir>/header.json             dataset_id, contract_version, synthetic, currency, branches, batch_order
<dir>/batches/<batch_id>.json batch_id, ingested_at, coverage[], records[]
```

In memory (`conformance.py`):

| Type | Holds |
|---|---|
| `AcceptedRecord` | A sale or return, its branch, times, derived business date, batch, lines, flags |
| `Line` | Product, quantity, unit price (sales) |
| `CoverageDeclaration` | Branch, data group, start, complete-through, batch |
| `Rejection` | Item, batch, position, reason |
| `ConformanceResult` | All of the above, effective coverage, snapshot identity |

The PostgreSQL mirror is `backend/operiq/db/schema.sql`; it has never run against PostgreSQL.

## Where code and specification differ

| Specification | Code |
|---|---|
| Refund amount, link state, and original sale line are on each return **line** (A1, Q-S5) | They are on the return header, and the link points to a sale |
| Conflicting identifiers within one batch: reject both | The first is kept |
| Identifiers are unique within their entity | A sale and a return cannot share one |
| Over-return or product mismatch is flagged | Not flagged |
| Late recording and late ingestion are reported | Not reported |
| Product category is required | No product records |

## Open points in the specification

- Q-S9 rejects a *batch* that shrinks coverage; the Q-S11 table gives the scope as *record*, and Q-S12 calls out-of-sequence the only batch-level rejection. The code rejects the batch.
- Nothing says whether coverage may reach past the batch's ingestion time. The code accepts it, which can produce a false shortfall.
- The specification's "Prior art" note says there is no code; that is out of date.
- Its list of unresolved items (currency, tax, events outside coverage, and others) still applies.
