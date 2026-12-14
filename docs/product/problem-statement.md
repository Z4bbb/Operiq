# Problem statement

## The operational problem

A retailer with several branches sees that one branch sold less than usual last week. Finding out why means pulling sales, returns, stock movements, and supplier orders from different places, deciding whether the drop is unusual at all, and separating what the data shows from what someone guesses. The data is often late, partial, duplicated, or inconsistent, which makes a wrong explanation easy to reach.

A concrete failure from this project's own development: days whose data had not arrived were counted as zero sales, and an unaffected branch was reported as having a shortfall. That case is fixed, though a related one remains open ([known issue 1](../planning/roadmap.md#known-issues)). It is the kind of error the project exists to avoid.

## Why it may matter

The working hypothesis is that shortfalls are noticed late, diagnosis takes significant manual time, and unsupported explanations lead to the wrong follow-up. **None of this has been measured or confirmed with a business.**

## Assumptions that need validation

| Assumption | How it could be tested |
|---|---|
| Operations managers at multi-branch retailers are the right users | Interviews |
| They find shortfalls late and spend significant time diagnosing them | Interviews, observing current practice |
| Their systems hold the needed data and can export it | Ask first about timestamped stock movements and supplier receipts |
| Traceable attribution with an unexplained remainder is more useful than a dashboard with alerts, a database chatbot, or an automated report | Show sample reports to target users |
| Recommendations limited to verification and investigation are useful | Show sample reports to target users |

## Limits of the public-data approach

- A public dataset is not a customer. It can show that the pipeline handles real structure and noise, not that anyone needs the result.
- Real anomalies usually come without a verified cause, so explanations cannot be scored against truth. Controlled synthetic scenarios cover that, and they share their author's assumptions.
- Public data may lack returns, inventory, or supplier records, or enough history.
- Its collection process, completeness, and corrections may be undocumented.
