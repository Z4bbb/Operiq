# Security and reliability

Operiq is a local project tool. It is **not production-ready** and has had no security review.

## Today

| Area | State |
|---|---|
| Network | The pipeline makes no network calls |
| Secrets | None needed to run; `.env` files are git-ignored; the Compose file requires the database password from the environment |
| Database exposure | Compose binds PostgreSQL to `127.0.0.1` only |
| Queries | The loader passes values as query parameters |
| Reproducibility | Same input, configuration, and as-of time give identical output |
| Immutability | No update path; a loaded dataset cannot be overwritten |
| Failure reporting | Unusable datasets stop the run; the CLI exits with code 2 |

## Known weaknesses

Dataset files are input that should not be trusted, especially once they come from public sources.

- A batch identifier is used to build a file path, so `batch_order` can point at `.json` files outside the dataset folder.
- A list where a text reference or branch is expected crashes validation with a `TypeError` instead of rejecting the record.
- A branch identifier from the dataset becomes part of the output file name without being checked.
- Datasets are read fully into memory; no size limits.

These are listed with the other [known issues](../planning/roadmap.md#known-issues).

## Needed as planned features arrive

| With | Consideration |
|---|---|
| Public datasets | Respect licenses; check for personal data before storing or publishing |
| An external LLM | Only the evidence package leaves the machine. Keep the API key out of the repository. Decide what may be sent before any business data is involved |
| LLM and agent | Text in datasets (product names, reasons) is data, never instructions. Tools are allow-listed and read-only; budgets bound the loop |
| Scheduled runs | Run identity, retries, partial failure, and alerting when a run does not happen (all undecided) |
| External actions | Human approval first |
| A business pilot | Access control, audit trail, retention, backups (see [scope and limitations](../product/scope-and-limitations.md#before-a-real-business-pilot)) |
