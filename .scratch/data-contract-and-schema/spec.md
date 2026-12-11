# Spec: Data contract and database schema

Status: ready-for-agent

Specification item 1 of the Operiq specification order (`docs/product/discovery-summary.md`). It defines what data a retailer must provide, what each record means, and what the system observably does with it. It is a contract, not an implementation: no schema statements, application code or datasets are part of it.

Terms follow `GLOSSARY.md`. Consequential decisions follow ADR-0001 to ADR-0006. Every statement is labeled **Decided** (accepted by the developer in the Q-S1 to Q-S12 session), **Assumption** (adopted to make the contract coherent, not separately discussed, needs confirmation), or **Unresolved** (deliberately not decided). The six Milestone 1 assumptions were approved afterwards and are recorded as decisions A1 to A6, so no Assumption items remain. Section "Conflicts and ambiguities found" lists what needs review before this spec is used. The `ready-for-agent` label was requested by the developer. Section "Unresolved items and what they block" classifies which open items must be settled before the held-out world is frozen (ADR-0005) and which belong to other specs. Correction-mechanics discovery is closed (Q-S12): rarer correction edge cases are deferred, not pending.

## Problem Statement

Operiq explains why a branch's weekly net sales deviated from expectation. Every conclusion it draws is only as sound as the data underneath it, and a retailer's operational data is routinely late, corrected, duplicated, partial, or internally inconsistent. Today nothing defines what data Operiq accepts, what a record means, how time and weeks are bounded, how a missing record differs from a day with no activity, or what happens when records conflict.

Without that definition, three things fail. The investigation could treat missing data as "nothing happened" and give false reassurance. Runs could not be reproduced, because corrections and late arrivals would rewrite history. And the synthetic worlds and the held-out evaluation could not be built to a stable target.

## Solution

A versioned data contract and relational schema with one observable seam: **dataset in, conformance result out**. A dataset is an ordered sequence of ingestion batches. The conformance result states, deterministically and with record-level provenance, which submissions were accepted or rejected and why, which data-quality conditions were flagged and where, what stock levels and availability follow from the ledger, how much complete history exists per branch and data group, and whether each investigation path is data-ready.

The contract keeps records immutable, separates three kinds of time, makes coverage explicit, and keeps data readiness distinct from statistical eligibility and from investigation findings.

## User Stories

1. As a retailer's data steward, I want a precise list of the records and fields Operiq needs, so that I know what to export before any analysis is possible.
2. As a retailer's data steward, I want timestamps with an explicit offset normalized, so that my branches' local times cannot be misread.
3. As a retailer's data steward, I want a timestamp without an offset or zone rejected as ambiguous, so that a silent daylight-saving error cannot corrupt a week.
4. As a retailer's data steward, I want each branch to have its own time zone, so that multi-zone chains are represented correctly.
5. As an operations manager, I want weeks to be Monday to Sunday in each branch's local dates, so that weekly figures match how the branch actually traded.
6. As an operations manager, I want a missing day to be distinguishable from a day with no sales, so that an export outage is never read as a quiet week.
7. As a retailer's data steward, I want to declare which period each data group is complete for, so that Operiq never has to guess where my data ends.
8. As a retailer's data steward, I want coverage declared separately for sales and returns, inventory movements, and purchase orders, so that systems with different histories are handled honestly.
9. As a retailer's data steward, I want a batch that tries to shrink previously declared coverage rejected, so that earlier results cannot be undermined.
10. As a retailer's data steward, I want every record to carry a stable source identifier, so that resends and corrections can be recognized.
11. As a retailer's data steward, I want an identical resend to be harmless, so that re-exporting overlapping data does not double count.
12. As a retailer's data steward, I want a conflicting resend rejected without overwriting the original, so that a data error cannot silently change history.
13. As a retailer's data steward, I want to correct a record by submitting a new linked record, so that the original and the correction both remain on file.
14. As an auditor of results, I want accepted records to be immutable, so that any past run can be explained from the data it saw.
15. As a developer, I want the business event time, the source's recording time, and Operiq's ingestion time kept separate, so that I can tell when something happened, when the source knew, and when Operiq could have known.
16. As an evaluator, I want as-of calculations to use ingestion time, so that I can reproduce exactly what the system knew at a past run.
17. As an evaluator, I want a later batch never to change an earlier as-of result, so that historical runs stay stable.
18. As a data steward, I want late source recording and late ingestion reported as different things, so that I can find where the delay originates.
19. As a retailer's data steward, I want a record that references something not yet received rejected with the missing target named, so that I know what to resend.
20. As a retailer's data steward, I want to resubmit a rejected record under the same identifier once its target exists, so that fixing an ordering problem needs no special procedure.
21. As an auditor of results, I want a rejected record and its later resubmission linked, so that I can see how an incomplete dataset became complete.
22. As a developer, I want a rejected submission with a missing identifier still traceable to its batch and position, so that no bad input disappears unexplained.
23. As an operations manager, I want returns without a known original sale accepted when they say why, so that net sales is not overstated by dropped returns.
24. As an operations manager, I want a return's refund amount recorded as given, so that my net sales reflects what was actually refunded.
25. As a returns analyst, I want returns attributed to the branch and date where they were recorded, so that they match the period in which the money moved.
26. As a returns analyst, I want returns with no original sale date shown in an explicit unattributed group, so that no return is dropped or given an invented date.
27. As a developer, I want inventory movements to be signed, typed, whole-unit changes, so that on-hand stock can be derived from them alone.
28. As a developer, I want sign rules enforced per movement type, so that a mis-signed entry cannot corrupt stock.
29. As an operations manager, I want stock treated as unknown before a product's first movement at a branch, so that products I never tracked are not shown as permanently out of stock.
30. As a developer, I want movements at the same instant netted together, so that stock at an instant never depends on arbitrary ordering.
31. As an operations manager, I want negative stock kept as recorded and made visible, so that ledger problems are available for verification and not hidden.
32. As an operations manager, I want Operiq never to repair or rebalance my stock ledger, so that its evidence is never invented.
33. As a developer, I want supplier receipts to be ledger movements that may reference a purchase order line, so that the same fact is never stored twice.
34. As a procurement analyst, I want partial deliveries and differing quantities recorded as reported, so that the data reflects what really arrived.
35. As a procurement analyst, I want revised delivery dates and cancellations preserved as linked corrections, so that I can see both the original promise and the revision.
36. As an operations manager, I want each branch's weekly hours and dated exceptions supplied by me, so that closures are never inferred from missing sales.
37. As a developer, I want a fully available day derived from the schedule and the ledger, so that demand estimates use only days when stock was present for the whole open period.
38. As an operations manager, I want a closed day or a day with unknown stock to count as neither a stockout nor a fully available day, so that no lost sales are estimated where nothing can be known.
39. As a developer, I want a missing schedule to leave availability unknown, so that opening hours are never guessed.
40. As an operations manager, I want sales and returns outside declared hours flagged while deliveries and adjustments are not, so that normal back-of-house activity does not raise false alarms.
41. As an evaluator, I want every rejection, flag, and informational item reported deterministically with the batch and contract version, so that identical input always gives an identical result.
42. As a developer, I want data-quality flags never to change net sales, so that detection cannot be altered by a quality rule.
43. As an operations manager, I want a product-day with negative stock treated as availability-unreliable, so that no lost-sales estimate is built on a day the ledger contradicts.
44. As a developer, I want the count of consecutive complete weeks reported per branch and data group, so that the detection step can apply its own history requirements.
45. As a developer, I want each investigation path to report `runnable`, `runnable with reduced evidence`, or `not runnable`, so that data readiness is explicit.
46. As an operations manager, I want a path that could not run reported as `not investigated`, never `nothing found`, so that missing data is never false reassurance.
47. As a developer, I want data readiness, statistical eligibility, and findings kept as separate layers, so that a runnable path with an unreliable baseline is reported honestly.
48. As the author of the synthetic generator, I want the contract to define batches, coverage, late arrival, corrections, and quality conditions, so that the generated worlds exercise every rule.
49. As an evaluator, I want synthetic data marked as synthetic inside the dataset, so that it can never be mistaken for real data.
50. As a developer, I want the contract to carry a version, and the catalog of conditions to be extensible by version, so that rules can grow without silently changing past results.
51. As a future experimenter, I want to add promotion, price-change, or event data later through a new contract version, so that out-of-scope-cause experiments need no MVP placeholder fields.
52. As a retailer's data steward, I want to correct a record by submitting a complete replacement, so that every stored record can be validated and read on its own.
53. As a retailer's data steward, I want to void a record that should never have existed, so that a duplicate entry stops counting without being erased.
54. As a retailer's data steward, I want a chain of corrections (original, then replacement A, then replacement B) to be accepted in one batch in any order, so that the result never depends on how my export was sorted.
55. As an evaluator, I want competing corrections of one record in one batch rejected, so that no result depends on an arbitrary choice between them.
56. As a procurement analyst, I want a cancelled purchase order line to stay visible with a `cancelled` status, so that the fact it was ordered and then cancelled is not lost.
57. As a retailer's data steward, I want a new reference to an original or superseded record to resolve to its current version, so that sending an older identifier is harmless.
58. As a retailer's data steward, I want a correction to be required to target the current version, so that stale corrections are caught instead of silently overwriting newer ones.
59. As an operations manager, I want an accepted return whose original sale is later voided to stay accepted and be flagged, so that net sales is never changed by a quality rule and the broken link is still visible.
60. As an evaluator, I want a batch whose ingestion time goes backwards rejected in full and preserved in the result, so that an as-of view never contains a record referring to something not yet ingested.
61. As a retailer's data steward, I want to re-enter a mistakenly voided record under a new identifier with a traceable link to the old one, so that the history stays honest without reviving the voided chain.
62. As an operations manager, I want each sale and return to be one transaction with its own lines, so that a whole transaction can be corrected or voided as a unit.
63. As a developer, I want a sale line's value always derived from its quantity and charged unit price, so that no stored total can contradict the line.
64. As a retailer's data steward, I want to be told that identifiers must be unique across all my branches, so that I namespace them in the export instead of colliding silently.
65. As an evaluator, I want a dataset's snapshot identity derived from its identifier and last included batch, so that a growing dataset needs no hand-maintained version.
66. As an evaluator, I want generation seeds and generator settings kept out of the dataset the pipeline reads, so that the pipeline can never learn how a world was built.

## Implementation Decisions

Index of the twelve decisions made in the session (Q-S1 to Q-S12), and the six Milestone 1 assumption decisions (A1 to A6) recorded afterwards, and where each appears:

| Decision | Subject | Section |
|---|---|---|
| Q-S1 | Time semantics | Time |
| Q-S2 | Immutability, corrections, three timestamps | Records and identity |
| Q-S3 | Ingestion batches and determinism | Datasets and batches |
| Q-S4 | Unresolved references | References |
| Q-S5 | Returns | Sales and returns |
| Q-S6 | Inventory movements | Inventory ledger |
| Q-S7 | Purchase orders and receipts | Purchase orders and receipts |
| Q-S8 | Operating hours and availability | Operating hours and availability |
| Q-S9 | Coverage and history | Coverage and history |
| Q-S10 | Required and supporting data per path | Path readiness |
| Q-S11 | Data-quality conditions | Data-quality conditions |
| Q-S12 | Corrections and chains | Corrections and chains (Q-S12); catalogs in Data-quality conditions |
| A1 | Header-and-line structure for sales and returns | Sales and returns (Q-S5) |
| A2 | Sale line value derived from quantity and charged unit price | Sales and returns (Q-S5) |
| A3 | One source system per data group; dataset-wide identifier uniqueness | Records and identity (Q-S2) |
| A4 | Constant branch time zone within a dataset | Time (Q-S1) |
| A5 | `source_recorded_at` on transactional records only | Records and identity (Q-S2) |
| A6 | Dataset header and derived snapshot identity | Datasets and batches (Q-S3) |

### Seam and interface

**Decided.** The contract exposes one public seam: a dataset and a contract version go in, a conformance result comes out. There are no separate public interfaces for the schema, the validator, or the derivations. The result is deterministic for the same dataset, contract version and as-of time.

The conformance result contains:

- The contract version, the dataset identity, and the as-of time it was computed for.
- For every submission: accepted, or rejected with a reason, the batch, and the position within the batch.
- Every flag and informational item, with its scope and record-level provenance.
- For each accepted record involved, enough provenance to explain acceptance, rejection, or a condition.
- Derived stock levels and availability per branch, product and business date.
- Coverage and consecutive complete-week history per branch and data group.
- A readiness status per branch, monitored week, and investigation path.

The as-of time is an input to the computation. **Unresolved:** which as-of time a given weekly run uses belongs to the run-orchestration spec.

### Time (Q-S1)

**Decided.**
- Every event time is an absolute instant with an explicit offset, normalized to UTC. A local wall-clock time with no offset or zone is rejected as ambiguous.
- Each branch has one IANA time zone.
- A business date is derived from an instant and the branch's zone. It is never supplied separately.
- A week is Monday to Sunday of branch-local business dates. Weekday medians use the local business weekday.
- Daylight-saving transitions use actual elapsed time, so a day can be 23 or 25 hours.
- **MVP limitation:** an operating day does not cross local midnight. Overnight operations are deferred.
- Operating-hours validation is event-type-aware. Sales and returns are expected during operating hours. Supplier receipts and adjustments may legitimately fall outside them. An event is flagged only when an expectation exists and is broken; if no expectation can be established, it is not flagged.

**Decided (A4).** Each branch has one constant IANA time zone throughout a dataset. Effective-dated time zone changes are outside the MVP. Because reference data corrections are Unresolved, a wrongly supplied zone cannot be corrected within the MVP contract.

### Records and identity (Q-S2)

**Decided.**
- Every record has a stable source identifier, unique within its entity across the entire dataset, including across branches (A3). A record without one is rejected.
- Accepted records are immutable. The contract has no update operation.
- An identical resend is accepted once, noted as informational, and has no effect on derived values.
- A conflicting resend (same identifier, different content) is rejected. The original stays in force.
- A correction is a new record with its own identifier and a reference to the record it corrects. Superseded and voided records are excluded from the **effective record set** used for every derived value. Originals remain stored. The mechanics are defined in "Corrections and chains (Q-S12)".
- Transactional records carry three times: `event_at` (when it happened), `source_recorded_at` (when the source system recorded it), and `ingested_at` (when Operiq made it available, inherited from its batch).
- As-of calculations use `ingested_at`, because that is when Operiq could have known the record.
- A later correction never rewrites an earlier as-of result.
- Late source recording and late ingestion are reported separately.

**Decided (A3).** One source system per data group in a dataset. Identifiers must be unique within their entity across the entire dataset, including across branches; the export layer is responsible for providing appropriately namespaced identifiers. Multiple source systems per group are not supported in the MVP. Two records of one entity with the same identifier are therefore a resend (identical content) or a conflict (different content), even when they belong to different branches.

**Decided (A5).** `source_recorded_at` is required for transactional records (sales, returns, inventory movements, purchase orders and their lines), including corrections and voids. A void carries no `event_at`. It is not required for reference data (branches, products, suppliers), operating schedules, exceptions, or coverage declarations, which carry only the batch's `ingested_at` and, where relevant, an effective date. The result of a transactional record lacking a required field is Unresolved (see "Unresolved items and what they block").

**Decided (Q-S12).** Correction mechanics are defined in "Corrections and chains (Q-S12)". Reference data corrections (branch, product, supplier) remain outside that mechanism and are Unresolved.

### Datasets and batches (Q-S3)

**Decided.**
- A dataset is an ordered sequence of ingestion batches. Each has a stable identifier and an `ingested_at`, both carried inside the dataset. The ingestion time is data, not the clock of the machine running the load.
- Every record belongs to exactly one batch and inherits its `ingested_at`. One timestamp per batch, meaning when its records became available to Operiq, is sufficient for the MVP.
- Rejection is per record. One invalid record does not block valid records in the same batch. Every rejection stays in the result with its reason and batch.
- In a real deployment, `ingested_at` is the actual availability time and is immutable once recorded.
- The synthetic generator must emit realistic batches and delays, including late-arriving records.
- **Batch ordering (Q-S12).** `ingested_at` must not decrease along the declared batch sequence. Each batch's `ingested_at` is compared with the highest `ingested_at` among the preceding accepted batches. If it is earlier, every record in that batch is rejected with the batch-level reason `batch out of sequence`, and every record and its provenance stays in the conformance result. A rejected batch never raises or lowers the running maximum. Batches are never reordered. Acceptance resumes with the first later batch whose `ingested_at` equals or exceeds the running maximum. This is the only batch-level rejection; every other rejection stays per record, as above.
- **Equal timestamps (Q-S12).** The ordered batch sequence is the tie-breaker when batches have identical `ingested_at`. File position and record position are never used. An as-of time T includes every batch with `ingested_at` at or before T, so equal timestamps are all included; the sequence decides precedence, never inclusion.

**Decided.** A rejected submission with a missing or invalid identifier is still traceable to its source row or submission. Every submitted item therefore carries its batch and its position within the batch.

**Decided (A6).** A dataset carries a header with `dataset_id`, `contract_version`, and a synthetic-data marker (required by `CLAUDE.md`). There is no manually maintained dataset version. **Snapshot identity** is derived from the dataset identifier and the last batch included, so a dataset that grows by a batch has a new snapshot identity without any stored field changing. Generation seeds and generator configuration are kept in the generator manifest and execution provenance, not in the pipeline's input contract, so the pipeline never sees how a world was generated (ADR-0005).

### References (Q-S4)

**Decided.**
- A reference must resolve against records accepted in earlier batches or present in the same batch. Order within a batch does not matter.
- An unresolved reference rejects the referencing record with an explicit reason naming the missing target.
- A rejected record may be resubmitted in a later batch under the same source identifier, since the first submission was never accepted. It is accepted once the reference resolves.
- There is no pending state, no conditionally accepted record and no dangling reference.
- A later successful resubmission never rewrites an earlier as-of result. An earlier run keeps reflecting what was available at its own as-of time, including the rejection.
- A rejected record and its eventual resubmission stay traceable to each other. **Unresolved:** how that submission history is represented (see also correction-chain representation).
- How references interact with corrections, voids and chains is defined in "Corrections and chains (Q-S12)". In short: a **reference** to any member of a chain that still has an effective version is accepted and resolves to that version; a **correction** must target the currently effective member.

### Corrections and chains (Q-S12)

**Established principles** underneath (standard practice, not Operiq-specific): append-only history with compensating records; separating event time from knowledge time; one current version per chain; order-independent evaluation; referential integrity. Everything below is a **project choice**, **Decided** unless stated. Correction-mechanics discovery is closed. No additional correction operations exist, and rarer edge cases are deferred, not pending.

**A. Operations and chains**
1. A correction is a new record with its own identifier, one target, and an operation: `replace` or `void`.
2. `replace` carries the complete corrected record. `void` carries no content and is final for its chain.
3. A correction must target the currently effective member of its chain. Chains are linear.
4. A replacement may not change entity type or, for lines, the parent. To change either, void and re-enter.

**B. Resolution within and across batches**
5. Corrections in one batch are resolved by explicit target dependencies, never by file or record position. A valid chain (original, then replacement A, then replacement B) may appear in any order, with an identical result.
6. A record is accepted only if it is valid on its own and every record it references, including its correction target, is accepted. A correction whose target was rejected is rejected as an unresolved reference, and so are its dependents.
7. Cycles, including self-reference, are rejected for every correction involved.
8. Competing corrections are corrections that target the same record. Across batches, the first accepted one wins by batch sequence and the later one is rejected as `correction target superseded`. Within one batch, all competing corrections are rejected, because there is no order to choose between them.
9. Competing corrections are counted only among corrections that are otherwise acceptable. A correction that would be rejected anyway does not block a valid correction of the same record.
10. Two records with the same identifier and different content in one batch are both rejected as conflicting. Identical duplicates in one batch are accepted once and the rest are informational resends.

**C. Ordering**
11. The ordered batch sequence is the tie-breaker for equal `ingested_at`. An as-of time T includes every batch with `ingested_at` at or before T.
12. `ingested_at` must not decrease along the batch sequence; each batch is compared with the highest `ingested_at` among preceding accepted batches; a batch earlier than that maximum is rejected in full as `batch out of sequence`, preserved in the result, and never changes the running maximum. Batches are never reordered. (Full wording under "Datasets and batches".)

**D. References**
13. A **new reference** to any member of a chain that still has an effective version is accepted and resolves to the effective version as of the relevant as-of time. This includes originals and superseded intermediate replacements.
14. A new reference, or a new correction, to a chain ending in a void is rejected as `chain voided`. A new reference or correction to a line whose parent is voided is rejected as `parent voided`.
15. A correction is stricter than a reference: it must target the current effective member. A correction to a superseded member of a still-effective chain is rejected as `correction target superseded`. A reference to the same member is accepted.
16. An already-accepted record whose referenced chain, or its parent, is later voided remains accepted, keeps its value, and receives the `references an ineffective record` flag with the reason (chain voided, or parent voided). Net sales is unchanged.
17. The effective version of a purchase order line with status `cancelled` is still effective, so references to it are accepted.

**E. Cancellation and re-entry**
18. A purchase order line cancellation is a complete `replace` with status `cancelled`. The line stays in the effective record set. Status is carried on the line only, with values `active` and `cancelled`. A void means "should never have existed"; a cancellation means "existed and was cancelled". They are not interchangeable.
19. A replacement may set a cancelled line back to `active`.
20. Voids are final. Re-entry uses a new identifier and starts a new chain. An optional **re-entry link** is traceability only: it resolves under Q-S4, must have the same entity type, and never restores or changes the old chain or redirects other records' references. If its target chain is not voided, the link is reported as informational and not rejected.

**F. Effects and outcomes**
21. Effect is determined by `ingested_at`. A voided parent header makes its lines ineffective. Inventory movements are never changed by corrections to other records. A rejected correction has no effect, is reported with its reason, and is traceable to its target.

**Derived consequence (approved with the decision).** For new references, effectiveness is evaluated on the state after all of a batch's accepted corrections, to stay order-independent. A new record referencing a chain that the same batch voids is therefore rejected as `chain voided` and is not accepted and flagged.

**How references and corrections differ**

| Situation | Outcome |
|---|---|
| New reference to the original or a superseded member of a chain that has an effective version | Accepted; resolves to the effective version |
| New reference to a chain whose effective version is a `cancelled` purchase order line | Accepted |
| New reference to a chain ending in a void | Rejected: `chain voided` |
| New reference to a line whose parent is voided | Rejected: `parent voided` |
| Correction targeting the current effective member | Accepted |
| Correction targeting a superseded member of a still-effective chain | Rejected: `correction target superseded` |
| Accepted record whose referenced chain or parent is voided later | Stays accepted; flagged `references an ineffective record` |

**Reference consistency.** A stored reference is never changed. Derived values follow the chain to the effective version as of the as-of time.

| Referencing record | Points at | Uses the effective version for |
|---|---|---|
| Return line | Original sale line | Quantity and product for over-return and product-mismatch flags; branch and business date for the original sale week |
| Sale movement | Sale line | Quantity for the mismatch flag |
| Return restock movement | Return line | Quantity and existence of the line |
| Supplier receipt movement | Purchase order line | The line's effective content and status |
| Sale line, return line, purchase order line | Header | Whether the line is effective |
| Any correction | Chain's current effective member | Conflict, supersession, voiding |

**Scope of the `references an ineffective record` flag.** It covers an accepted record that has a reference pointing at a voided chain or a line under a voided parent, including a `sale` movement pointing at a voided sale line. It does **not** resolve: a `sale` movement with no sale line link at all (whether the link is mandatory per movement type is Unresolved), or a sale line with no sale movement (Unresolved).

**Deferred, not decided (Q-S12 closed):** cancellation time and downstream interpretation; whole-order cancellation beyond cancelling each line; receipts against cancelled lines; receipt product versus order line product validation; corrections that move a record across coverage boundaries; representation of correction chains in the conformance result; reference data corrections.

### Sales and returns (Q-S5)

**Decided.**
- A return line may reference the original sale line. If it does, the reference must resolve under the rule above.
- A return line without a reference must declare why: `predates dataset` or `unknown`. A return with neither a reference nor a declared reason is rejected. A legitimately unlinked return is distinct from a linked return rejected for an unresolved reference.
- A `predates dataset` return may supply the original sale date, optionally. An `unknown` return has none. `predates dataset` means the original sale date falls before the branch's `sales and returns` coverage start.
- A return is attributed to the branch and business date where it was recorded. The original sale's branch stays available when a link exists.
- Each return line carries its own quantity and refund amount. Refund value is never inferred from the original sale price.
- All accepted returns count in full toward returns totals and net sales.
- Returns with no original sale date appear in an explicit `unattributed` group in the original-sale-week breakdown. They are never dropped or given an invented date.
- Unit price on a sale line is the actual price charged.

**Decided (A1).** Sales and returns use transaction headers and lines. Headers carry transaction-level information (branch, `event_at`, `source_recorded_at`). Lines carry product-level quantities, prices or refund amounts, and applicable references: a sale line has a product, a whole-unit quantity above zero, and the unit price actually charged; a return line has a product, a whole-unit quantity above zero, a refund amount, a link state, and the original sale line reference when linked.

**Decided (A2).** The value of a sale line is derived as quantity multiplied by the actual unit price charged. No separately stored or editable line total exists. Discounts are reflected in the charged unit price for MVP purposes, and there is no discount field. A return's value is its own refund amount (above), not derived from a sale price. Currency and tax treatment remain Unresolved; Milestone 1 uses one explicitly declared synthetic currency.

**Unresolved:** currency (a single currency per dataset is the likely case, not decided); tax treatment, namely whether amounts are inclusive or exclusive of tax; whether branch and product carry display names (a report-contract question); the vocabulary of return reasons (closed set or source-supplied codes) and the `unspecified` handling.

### Inventory ledger (Q-S6)

**Decided.**
- A movement is a signed whole-unit quantity change for one product at one branch at one instant. It carries a type from a closed set: `opening balance`, `sale`, `return restock`, `supplier receipt`, `adjustment`.
- An adjustment carries a reason from a closed set: `stock count`, `damage or loss`, `other`.
- Sign expectations: sales remove stock; supplier receipts and return restocks add stock; opening balances cannot be negative; adjustments may go either way. A sign contradicting the type is rejected. A zero-quantity movement is rejected.
- On-hand stock at an instant is the sum of effective movements up to and including that instant. Movements at the same instant are netted together.
- A branch-product pair has a defined stock level only from its first movement. Before that, stock is **unknown**, not zero. Unknown stock is never a stockout or a fully available day.
- Sale movements are explicit ledger records linked to sale lines, not silently derived from sales. A return restocks only through an explicit movement linked to the return line; a return with no such movement is treated as not restocked, without a flag.
- Negative stock is accepted exactly as recorded. Operiq never clamps, repairs, reconciles, or rewrites the ledger. Physical counts appear as adjustments, and Operiq only reports on them.
- Not in the MVP: branch transfers, fractional quantities, separate stock locations such as backroom versus shelf. These are documented limitations. "Available" means on hand at the branch, which is not necessarily on the shelf, and phantom inventory is undetectable.

### Purchase orders and receipts (Q-S7)

**Decided.**
- Three entities: a supplier (identifier, name), a purchase order (identifier, branch, supplier, order time), and a purchase order line (the order, the product, the ordered quantity, the expected delivery date, and a status of `active` or `cancelled`, see Q-S12).
- The expected delivery date is a business date in the receiving branch's zone, not a timestamp.
- A receipt is a `supplier receipt` movement with a positive quantity. Its `event_at` is the actual receipt time. It may reference a purchase order line; the reference is optional. There is no separate delivery entity.
- Several receipts against one line are partial deliveries. Quantities are recorded as reported, even when they differ from the ordered quantity. That is not an error.
- Revised delivery dates and changed quantities are `replace` corrections that preserve the original. A cancellation is a complete `replace` with status `cancelled`, and the line stays in the effective record set (Q-S12). Cancellation time, whole-order cancellation, receipts against cancelled lines, and how cancelled lines are excluded from outstanding-order and supplier-delay interpretation are Unresolved and belong to the investigation spec.
- Delay and overdue status are derived, not stored. Partial-delivery interpretation belongs in the investigation spec.
- An unreceived line is not proof the supplier failed to deliver: the receipt record may be missing or late. The investigation logic must preserve that distinction.
- Documented limitation: a delivery that has physically arrived but is not posted cannot be told apart from a late delivery using this contract alone.
- Not in the MVP: supplier lead-time statistics, costs, central-warehouse hops, and separate arrival versus posting records.

### Operating hours and availability (Q-S8)

**Decided.**
- A branch has a weekly schedule: for each weekday, either closed or one open time and one close time in local time. A schedule is effective from a business date. A change is a new effective-dated record.
- Dated exceptions override the schedule for one branch and one business date: closed all day, or different hours. They are supplied by the retailer. Closures are never inferred from missing sales.
- One open interval per day. Split shifts and overnight operation are deferred. Close is after open on the same local date. A zero-length or otherwise invalid interval is rejected or flagged under the data-quality rules, and is never a valid operating day.
- The operating period of a branch on a business date is the effective open-to-close interval after exceptions. Its length is real elapsed time.
- A product is unavailable at an instant within the operating period when its stock is known and at or below zero, after netting all movements at that instant. The unavailable share of the day is the unavailable time divided by the operating period's length.
- A fully available day for a branch, product and business date requires a known operating period, known stock from the opening instant onward, and positive stock at every instant of the operating period.
- Closed days and days with partly unknown stock are neither fully available days nor stockouts, and produce no lost-sales estimate.
- If no schedule covers a branch and date, operating hours and availability are unknown and are never guessed.
- Documented limitation: undeclared closures can appear as zero-demand days.

### Coverage and history (Q-S9)

**Decided.**
- Coverage is declared explicitly, never inferred from the first and last record. It is declared per branch for three data groups: `sales and returns`, `inventory movements`, `purchase orders`. Each declaration has a start business date and a `complete through` business date.
- Declarations are carried in batches and evaluated as of the batch's `ingested_at`. Coverage cannot shrink: a batch that tries to shrink it is rejected.
- Inside declared coverage, no record means no recorded activity occurred. Outside coverage, activity is unknown and is never treated as zero.
- A complete week is a Monday-to-Sunday week lying entirely inside a group's effective coverage for that branch.
- The conformance result reports consecutive complete-week history per branch and group. Applying the 16-week and 8-error requirements, and the "no reliable baseline" outcome, belongs to the detection spec (ADR-0004).
- One contiguous coverage range per branch and group in the MVP. Mid-history gaps are deferred; a dataset with a known gap declares its coverage start after the gap.
- A coverage declaration is the source's assertion of completeness, not a guarantee of accuracy. Data-quality validation still applies inside it.
- A later batch advancing coverage never changes what an earlier as-of run considered complete.

### Path readiness (Q-S10)

**Decided.**

| Part | Required | Supporting |
|---|---|---|
| Pipeline-wide | Branch with time zone; product with identifier and category | |
| Detection | `sales and returns` coverage over the monitored week and relevant history | |
| Returns path | `sales and returns` coverage | Original sale links and dates (otherwise `unattributed`); return reasons (otherwise `unspecified`) |
| Inventory path | `inventory movements` coverage; operating schedules; sale-line unit prices | `purchase orders` coverage; receipt-to-order links |

- The conformance result gives one status per branch, monitored week and path: `runnable`, `runnable with reduced evidence` (listing what is missing), or `not runnable` (listing blocking gaps), evaluated as of the run's as-of time.
- A path that cannot run is reported as `not investigated`, never `nothing found`. Missing supporting data never implies the corresponding event did not occur: no purchase order coverage reads "supplier evidence unavailable", never "no supplier delay".
- **Three layers are kept separate:** data readiness, statistical eligibility, and investigation findings. `runnable` is only data readiness. A path can be runnable and still have no reliable baseline; that is reported separately and does not change its readiness status.
- Product category is required and must not silently disappear from the returns breakdown. The relevant selling price for a lost-sales estimate is chosen in the investigation spec.
- **Unresolved, for the investigation spec:** the minimum number of fully available days needed for a demand estimate.

### Data-quality conditions (Q-S11)

**Decided.** Two outcomes only: reject records that cannot be represented soundly or contradict a contract definition; accept and flag records that are well formed but suspect. Informational items stay visible without affecting readiness or eligibility.

| Condition | Outcome | Scope |
|---|---|---|
| Missing identifier; conflicting identifier across batches; ambiguous timestamp; unresolved reference (names the missing target; includes correction targets and dependents of rejected records); return with no link and no declared reason; coverage shrink; invalid operating interval | Rejected | Record |
| Sign contradicting the movement type; zero-quantity movement | Rejected | Record |
| **Q-S12:** conflicting identifiers within one batch | Rejected (both) | Record |
| **Q-S12:** `correction target superseded` (corrections only) | Rejected | Record |
| **Q-S12:** `chain voided` (new reference or correction) | Rejected | Record |
| **Q-S12:** `parent voided` (new reference or correction) | Rejected | Record |
| **Q-S12:** competing corrections | Rejected (all, within one batch) | Record |
| **Q-S12:** correction cycle | Rejected (all involved) | Record |
| **Q-S12:** correction entity type mismatch; parent change; void carrying content | Rejected | Record |
| **Q-S12:** `batch out of sequence` | Rejected (every record of the batch) | Batch |
| Negative stock (on-hand below zero at any instant) | Flagged | Product-day |
| Sale or return outside operating hours or during a declared closure | Flagged | Record, branch-day |
| Sale movement quantity differs from its linked sale line | Flagged | Record |
| Return quantity exceeds the linked sale, or product differs from the linked sale (effective version) | Flagged | Record |
| **Q-S12:** `references an ineffective record`, reason: chain voided, or parent voided | Flagged | Record |
| Late source recording; late ingestion; identical resend (including identical duplicates within one batch) | Informational | Record |
| **Q-S12:** re-entry link to a chain that is not voided | Informational | Record |

The label "target not effective" is retired. It is split into `correction target superseded`, `chain voided` and `parent voided`, so a reference to a superseded member of a still-effective chain is never rejected.

- Every flag has an explicit scope: record, product-day, branch-day or branch-week.
- **Flags never alter net sales.** Every accepted, effective sale and return counts, suspect or not.
- A product-day with a negative-stock condition is **availability unreliable**: neither a fully available day nor a stockout, excluded from demand estimation and lost-sales estimates, and preserved as evidence for verification. On-hand of exactly zero is not negative and is a valid stockout. The accepted sales and returns of that day stay in net sales. The branch-week is not automatically excluded from detection.
- Which independently produced flags justify excluding historical weeks from baseline error estimates is decided by the detection spec. Flags are produced independently of Operiq's own outputs, so there is no feedback loop (ADR-0004).
- Every rejection, flag and informational item is reported deterministically with provenance, batch and contract version. Flags do not change data-readiness statuses.
- The catalog is extensible through contract versioning. The contract carries a version, and the version appears in every conformance result.

### Extensibility

**Decided.** The contract must stay extensible for future experiments with promotions, price changes and other out-of-scope causes without requiring those fields in the MVP. They are added as new entities in a new contract version. No placeholder fields are included. The agent experiment will need such data to discover causes outside the two paths.

### Schema form

**Decided (ADR-0006).** PostgreSQL is used for relational modeling, constraints and referential integrity, not for performance. Referential integrity is enforced directly, which the reject-and-resend rule makes possible, since no accepted record can have a dangling reference. Table definitions and constraints are an implementation task and are not part of this spec.

## Testing Decisions

**What makes a good test here.** Tests assert only on the conformance result for a given dataset, contract version and as-of time: what was accepted or rejected, which flags and statuses appeared, what stock and availability were derived. They do not assert on how checks are organized internally. One seam does not mean one large test; tests are grouped by behavior.

**Seam.** Dataset in, conformance result out (Decided). No separate public seams for the schema, validator or derivations.

**Behavioral groups:**

- Record acceptance and rejection, including every rejection reason in the catalog.
- Time: offset normalization, rejected ambiguous timestamps, business date derivation across zones, Monday-to-Sunday weeks, daylight-saving days.
- Referential integrity and reject-and-resend, including resubmission traceability and as-of stability.
- Duplicates: identical resend, conflicting resend, a rejected submission with a missing identifier.
- Corrections: `replace` and `void`; complete replacement; chains of corrections in one batch in any order with identical results; cycles; competing corrections within and across batches; otherwise-acceptable counting; superseded versus current targets; reference versus correction behavior; voided chains and voided parents; the `references an ineffective record` flag and its unchanged effect on net sales; cancellation as `replace` with status `cancelled` and reinstatement; re-entry links; rejected corrections having no effect and staying traceable.
- Batch ordering: non-decreasing `ingested_at`, the running maximum, a rejected batch not changing it, equal timestamps resolved by sequence, and no batch reordering.
- Late records: late source recording versus late ingestion.
- Inventory derivation: signed movements, same-instant netting, unknown versus zero, negative stock.
- Availability: schedules, exceptions, unavailable intervals, fully available days, closed days, missing schedules.
- Returns: linked, `predates dataset`, `unknown`, undeclared (rejected), unattributed grouping.
- History sufficiency: complete weeks, coverage declarations, coverage shrink rejection, absence inside versus outside coverage.
- Path readiness: all three statuses, `not investigated` versus `nothing found`, readiness separate from eligibility.
- Data-quality flags: scope, exclusion from estimates, no effect on net sales, event-type-aware timing.
- Determinism and provenance: the same input gives the same result; the result carries the contract version and record-level provenance.
- Transaction structure and identity (A1 to A6): headers and lines; derived line value with no stored total; identifier uniqueness across branches; one constant time zone per branch; `source_recorded_at` required for transactional records and corrections and not for reference data, schedules, exceptions or coverage declarations; header contents and derived snapshot identity.

**Acceptance criteria.**

1. For identical dataset, contract version and as-of time, two runs give identical conformance results.
2. Loading a later batch never changes the result computed as of an earlier time.
3. Every submitted item appears in the result as accepted or rejected, each rejection with a reason and a batch and position.
4. A record with an unresolved reference is rejected naming the target, and is accepted when resubmitted after the target exists.
5. Unknown stock is never reported as zero, a stockout, or a fully available day.
6. A product-day with negative stock is reported availability-unreliable and produces no lost-sales estimate, while its sales and returns remain in net sales.
7. A return with no link and no declared reason is rejected; with a declared reason it is accepted and counts in net sales.
8. Absence inside declared coverage is reported as no activity; absence outside it as unknown.
9. A path missing a required input is `not runnable` and reported as `not investigated`.
10. Operating-hour flags are raised for sales and returns and never for receipts and adjustments.
11. Every Unresolved item is either decided or explicitly carried into a dependent spec before the held-out world is frozen, as classified in "Unresolved items and what they block".
12. A correction chain delivered in one batch in any record order gives an identical result.
13. A new reference to a superseded member of a still-effective chain is accepted and resolves to the effective version, while a correction to that member is rejected as `correction target superseded`.
14. A new reference to a chain ending in a void, or to a line under a voided parent, is rejected; an already-accepted record in the same situation stays accepted, keeps its value, and is flagged, with net sales unchanged.
15. A batch whose `ingested_at` is below the running maximum is rejected in full and preserved, does not change the running maximum, and a later batch at or above the maximum is accepted. Batches are not reordered.
16. A cancelled purchase order line remains in the effective record set and can be reinstated by a later replacement.
17. Sales and returns load as transactions with lines. A sale line's value equals its quantity times its charged unit price, and no stored line total exists to disagree with it.
18. Two records of one entity with the same identifier and different content are conflicting even when they belong to different branches; identical content is a resend.
19. The conformance result reports `dataset_id`, `contract_version`, and the snapshot identity (dataset identifier plus last included batch). The dataset contains no generation seed or generator configuration.
20. Reference data, schedules, exceptions and coverage declarations are not required to carry `source_recorded_at`; transactional records, corrections and voids carry it.

**Prior art.** None. The repository has no application code or tests yet. Tests need a real PostgreSQL instance; Docker and PostgreSQL are prerequisites and are **not installed**. `CLAUDE.md` forbids installing dependencies or modifying a database without explicit approval.

## Out of Scope

- Implementing the schema, the validator, or any application code; installing PostgreSQL or Docker; generating datasets.
- The synthetic generator and its scenarios (specification item 2). The contract only defines what the generator must be able to produce.
- Ground truth and evaluation labels. They are not part of a dataset and never visible to the pipeline (ADR-0005).
- Statistical eligibility, baseline calculation, and all open fallbacks listed in `docs/product/discovery-summary.md` (specification item 3).
- Investigation logic: delay and overdue derivation, partial-delivery interpretation, relevant selling price, the minimum fully available days (specification item 4).
- The evidence package, report layout, display names, and recommendation catalog.
- Run orchestration: which as-of time a run uses, retries, partial failure, the CLI, scheduling.
- Branch transfers, fractional quantities, stock locations, split shifts, overnight operation, mid-history coverage gaps, separate delivery arrival records, multiple source systems per group, and time zone changes within a dataset.
- Any correction operation other than `replace` and `void`, partial corrections, un-voiding, forked correction chains, and automatic correction of inventory movements.
- Real data ingestion and any retailer integration.

## Further Notes

### Conflicts and ambiguities found

None was silently resolved. Items 1 to 3 were found by the first cross-check and **resolved** by the Q-S12 documentation update; the rest are open.

1. **Resolved. Data contract scope wording.** `GLOSSARY.md` and `docs/product/discovery-summary.md` listed "supplier deliveries" as a contract component. This spec has no separate delivery entity: a receipt is a `supplier receipt` movement (Decided, Q-S7). Both documents were updated.
2. **Resolved. Negative-stock definition.** `GLOSSARY.md` defined the condition as a sale at "zero or negative" quantity. It now matches this spec: on-hand below zero at any instant, exactly zero being a valid stockout.
3. **Resolved. 16-week history.** `docs/product/discovery-summary.md` presented the 16-week history as part of the data contract. It now says the contract reports complete-week history and detection applies the requirement (ADR-0004).
4. **"Late ingestion" has no definition.** Q-S2 defines late source recording as a recorded time after the end of the week containing the event. Applied literally to ingestion, a normal nightly export of Sunday sales ingested early Monday is "late". A threshold or tolerance is needed.
5. **Events outside declared coverage.** Records dated before a coverage start, or after `complete through`, are not covered by the Q-S9 to Q-S11 decisions. How they are handled (reject, flag, ignore) is open.
6. **Sale with no linked sale movement.** Q-S11 flags a quantity mismatch between a sale movement and its sale line. A sale line with no movement at all is not in the catalog.
7. **Timing expectation of linked movements.** Sales and returns are expected in operating hours, receipts and adjustments are not. Whether `sale` and `return restock` movements inherit their parent's expectation, and whether `opening balance` has none, was not decided. A reasonable default is that they inherit it and are flagged only on the originating record to avoid double flags.
8. **Resolved. README.** `README.md` described AI agents investigating anomalies and listed the full planned stack, conflicting with ADR-0001 and ADR-0006. It was aligned with the accepted MVP direction.
9. **Status label.** The spec carries `ready-for-agent` as requested. The classification below says which open items block what.
10. **Sale movement links.** Q-S6 says sale movements are "linked" to sale lines, without saying whether the link is mandatory for each movement type. The `references an ineffective record` flag does not resolve this.

### Unresolved items and what they block

Nothing in the lists below is decided. Classification is the author's proposal for review.

**Milestone 1 assumptions: settled.** A1 to A6 are decided (see the sections above). Milestone 1 uses one explicitly declared synthetic currency.

**Must be settled before the held-out world is frozen** (they change acceptance behavior or amounts, so they must be stable before the contract is):
- Currency and tax treatment.
- Handling of events dated outside declared coverage, and corrections that move records across coverage boundaries.
- Whether the link is mandatory per movement type, and whether a sale line with no sale movement is flagged.
- Receipt product versus purchase order line product validation.
- Timing expectation of `sale`, `return restock` and `opening balance` movements.
- Definition of late ingestion.
- Reference data corrections and whether reference data changes over time (for example a product's category).
- Representation of correction chains and of rejected-record-to-resubmission history in the conformance result.
- Return reason vocabulary.
- The outcome for a record missing a required field or carrying an otherwise invalid field value. The Q-S11 catalog names specific rejections but has no general reason for this; found during the consistency review and not decided here.

**Carried into other specs** (do not block the contract):
- Cancellation time, whole-order cancellation, receipts against cancelled lines, and how cancelled lines are excluded from outstanding-order and supplier-delay interpretation (investigation spec).
- As-of time selection per run (run orchestration spec).
- Display names for branches and products (report contract).

**Do not block Milestone 1:** none of the "before the freeze" or "other specs" items is needed by a tiny generator, a sales and returns schema, a detector and a template report, provided that currency is a single stated synthetic currency in the generator spec and no records dated outside coverage are generated.

### Dependencies

- Specification item 2 (generator and scenarios) depends on this contract. The held-out world cannot be generated until the contract and schema are stable and the items classified "before the held-out world is frozen" are settled (ADR-0005).
- Specification items 3 and 4 consume the history facts, availability, flags and readiness statuses defined here.
- Docker and PostgreSQL must be approved and installed before any test of this contract can run.

### Edge cases to cover when tests are written

- A week spanning a daylight-saving change in a branch zone.
- A sale at one branch at an instant that falls on a different local date than at another branch.
- A return recorded at a branch other than the original sale's branch.
- A purchase order line that is received in several parts, over-received, or cancelled.
- A schedule change effective mid-week; an exception on a day the schedule marks closed.
- A product whose first movement occurs after opening on a given day.
- Stock that reaches exactly zero at the close instant; stock that is zero overnight and restored before opening.
- A negative balance that persists across several days.
- A batch that advances one group's coverage but not another's.
- A resubmission whose original rejection occurred in a batch ingested before an earlier as-of time.
- An identical resend and a conflicting resend in the same batch.
- A dataset with no `purchase orders` coverage at all.
- Operating hours with open equal to close, or close before open.
- A three-step correction chain delivered in one batch in reverse order.
- Two competing corrections of one record in one batch, and in successive batches.
- A reference to a superseded member of a chain versus a correction to the same member.
- A sale header voided after a return already linked to one of its lines was accepted.
- A same-batch void of a chain that another record in that batch references.
- A batch sequence in which a decreasing `ingested_at` is followed by batches still below the running maximum, then one at or above it.
- A header voided and re-entered, so its lines must be re-entered under the new header.

### Illustrative records

All records below are **synthetic and illustrative**, invented only to show meaning. They are not data from any real business and are not a generated dataset.

A return that cannot be linked, accepted because it declares why:

| Field | Value |
|---|---|
| Return line | R-0412-1 |
| Branch | B2 (zone Europe/Lisbon) |
| `event_at` | 2026-03-09T11:42:00+00:00 |
| Product / quantity | P-118 / 1 |
| Refund amount | 24.00 |
| Link state | `predates dataset` |
| Original sale date | 2025-11-02 (optional, supplied) |

A supplier receipt that is a partial delivery against an order line:

| Field | Value |
|---|---|
| Movement | M-77310 |
| Type | `supplier receipt` |
| Branch / product | B2 / P-118 |
| `event_at` | 2026-03-04T07:15:00+00:00 |
| Quantity | +30 (order line ordered 50) |
| Purchase order line | PO-210-3 |

A rejected submission with no identifier, still traceable:

| Field | Value |
|---|---|
| Batch / position | BATCH-0057 / 1,204 |
| Outcome | Rejected |
| Reason | Missing identifier |

A complete replacement correcting a sale line quantity (synthetic and illustrative):

| Field | Value |
|---|---|
| Record | S-9001-2b |
| Operation | `replace` |
| Corrects | S-9001-2 (current effective member) |
| Content | Product P-118, quantity 2, unit price 8.00, same parent sale as the original |

A cancellation of a purchase order line, kept visible (synthetic and illustrative):

| Field | Value |
|---|---|
| Record | PO-210-3b |
| Operation | `replace` |
| Corrects | PO-210-3 |
| Content | Same product, ordered quantity and expected delivery date as the original; status `cancelled` |
