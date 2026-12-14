# Operiq

Operiq explains why a retail branch's weekly net sales deviated from expectation, using evidence drawn from operational records, and says so plainly when the evidence cannot explain it. Terms below describe the domain; how they are computed or stored lives in specs and ADRs.

## Language

### Business and data

**Branch**:
A physical retail location whose operations Operiq monitors.
_Avoid_: Store, outlet, shop

**Net sales**:
The value of sales recorded in a period minus the value of returns recorded in that same period.
_Avoid_: Revenue, net revenue

**Data contract**:
The minimum set of operational records and history a retailer must provide for Operiq to run: sales and returns, inventory movements (which include supplier receipts), purchase orders, operating schedules, and coverage declarations.
_Avoid_: Data requirements, input schema

**Public dataset**:
Real-world data published by a third party under a stated license; the primary application data. Not data from a customer.

**Dataset adapter**:
The code that turns one source dataset into contract-conforming data, recording what it derived or assumed.

**Canonical model**:
The source-independent record structures that all analytics read.

**Ingestion batch**:
An ordered group of records made available to Operiq together, with an identifier and an ingestion time. A dataset is a sequence of ingestion batches.

**Dataset snapshot**:
A dataset as of its last included ingestion batch, identified by the dataset identifier and that batch.
_Avoid_: Dataset version

**Coverage declaration**:
The source's assertion, per branch and data group, of the business dates for which its records are complete. Inside coverage, no record means no activity occurred; outside it, activity is unknown.

**Movement ledger**:
The timestamped record of every change to a product's quantity at a branch; the source of truth for stock levels.
_Avoid_: Stock log, inventory snapshot

**Supplier delay**:
A supplier delivery received after its expected delivery date. Supporting evidence only, never proof of cause.

**Phantom inventory**:
Stock the movement ledger shows as present that is not physically available. Operiq cannot detect it.

**Negative-stock condition**:
On-hand quantity below zero at any instant, as recorded in the movement ledger. It makes the affected product-days unreliable availability evidence. Exactly zero is a valid stockout, not this condition.

**Correction**:
A new record that replaces or voids an earlier record without altering it. Originals are never edited.
_Avoid_: Amendment, edit, update

**Effective record set**:
The records in force at a given as-of time: for each chain of corrections its latest effective version, excluding voided chains and lines under voided parents. Every derived value is computed from it.
_Avoid_: Current data

### Detection

**Monitored week**:
The week whose net sales Operiq tests against expectation, normally the previous week.

**Monitored week incomplete**:
The outcome when the monitored week is not fully inside declared coverage. A matter of data readiness; nothing is computed.

**Expected net sales**:
A branch's baseline for the monitored week: the median of each weekday's net sales over the previous eight weeks, summed across the week.
_Avoid_: Forecast, prediction

**Deviation**:
Actual minus expected net sales for the monitored week, signed in currency.
_Avoid_: Variance, anomaly

**Shortfall**:
A negative deviation. The two investigation paths exist to explain shortfalls.

**Upward deviation**:
A positive deviation. Operiq reports it as above expected and offers no explanation.

**Rolling-origin error**:
The deviation the baseline method would have produced for a past week, using only the eight weeks before that week.

**Scaled MAD**:
The median absolute deviation of recent rolling-origin errors about their median, scaled to be comparable to a standard deviation. A robust spread estimate, not a calibrated one.

**Deviation score**:
The deviation divided by the scaled MAD, keeping its sign.

**Materiality**:
The minimum share of expected net sales a deviation must reach before it is investigated.

**Systematic bias**:
The median of recent rolling-origin errors, showing whether the baseline runs consistently high or low. It is reported and warned about, never used to adjust expected net sales.

**No reliable baseline**:
The outcome for a covered monitored week when history is too short or past errors are unusable for comparison.

### Investigation and evidence

**Investigation**:
The deterministic examination of a flagged shortfall through the available investigation paths.
_Avoid_: Agent run

**Investigation path**:
A route for gathering evidence about one family of causes. The MVP has two: inventory availability and abnormal returns.

**Abnormal returns**:
Weekly return value that exceeds its own baseline by both a robust-spread multiple and a materiality floor.

**Fully available day**:
A day on which a product was in stock for the entire operating day. Only these days inform normal-demand estimates.

**Lost-sales estimate**:
The estimated net sales lost while a product was unavailable: normal demand, prorated by the unavailable share of the day, times price. Always an estimate, never observed revenue.

**Returns contribution**:
The expected weekly return value minus the actual, estimated independently of the lost-sales estimate.

**Explained share**:
The proportion of the deviation covered by an investigation's estimates. Estimates from different paths are independent and may overlap, so they are not additive.

**Unexplained remainder**:
The part of the deviation no estimate covers. It is reported and never forced to zero.

**Evidence package**:
The stored, structured record of everything an investigation computed, with provenance. It is independent of any language model and is the only input to the narrator, the template report, and the agent experiment.

**Evidence ID**:
The identifier by which a claim cites one item in the evidence package.

**Confirmed finding**:
A statement fully supported by cited evidence.

**Possible explanation**:
A cause consistent with the evidence that the evidence cannot establish.

**Unsupported hypothesis**:
A candidate cause with no supporting evidence in the package. It must not be presented as an explanation.

**Insufficient evidence**:
The outcome when the available evidence cannot explain a deviation. A valid result, not a failure.

**Narrator**:
The language model component that writes a report from the evidence package. It has no data access and computes nothing.

**Validator**:
The deterministic check that every number and citation in a narration matches the evidence package.

**Template report**:
A report rendered from the evidence package without a language model; the fallback when the narrator is unavailable or fails validation.

**Recommendation catalog**:
The closed list of verification, investigation, and data-collection actions Operiq may recommend. It contains no operational decisions such as pricing or staffing.

**Eligible recommendation**:
A catalog action whose evidence conditions are met by a given investigation, determined by deterministic rules. The narrator may only select, order, and explain these.

**Fixed pipeline**:
The MVP investigation design in which deterministic steps compute the evidence package and the language model only narrates it.

**Agent experiment**:
A separately evaluated comparison of an agentic workflow with controlled tools against the fixed pipeline, on the same cases.

### Evaluation

**Backtest**:
Replaying historical weeks of real data as of each run time. It shows behavior, not whether an explanation is true.

**Held-out period**:
A later time span of a public dataset, set aside before tuning and used once for the independent evaluation.

**Synthetic fixture**:
A small synthetic dataset built to test one behavior or scenario.

**Synthetic world**:
A labeled-synthetic dataset generated under one set of assumptions about demand, noise, trends, and operational behavior.

**Development world**:
The synthetic world used for building, debugging, and tuning.

**Held-out world**:
A synthetic world with meaningfully different assumptions, frozen before tuning begins and reserved for a single final evaluation. Under ADR-0007 the independent evaluation uses a held-out period; whether such a world is also built is open.

**Consumed**:
The state of a held-out period or world once its results have been inspected and used to change a system version. It is then development evidence for that version, not independent evidence.

**Scenario**:
An injected situation in a synthetic world, such as a stockout following a late delivery, recorded in ground truth.

**Ground truth**:
The sealed record of each scenario's injected events, their actual consequences, and the intended causal relationships between them. Never visible to the pipeline.

**Unconstrained demand**:
What a product would have sold had it been in stock. Known only in synthetic worlds, where it is the truth for lost-sales estimates.

**Scorecard**:
The separate per-dimension evaluation results, each with its underlying counts. There is no composite score.

**Execution provenance**:
The record of what produced a result: world and dataset snapshot, seed and configuration, code version, analytics and threshold versions, and model and provider where a language model was involved.
