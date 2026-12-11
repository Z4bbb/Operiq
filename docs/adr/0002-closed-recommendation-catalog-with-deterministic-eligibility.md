# Recommendations come from a closed catalog with deterministic eligibility

Operiq recommends only actions from a predefined catalog of verification, investigation, and data-collection steps. Deterministic rules decide which catalog actions are eligible for a given investigation; the LLM may select, order, and explain eligible actions but cannot invent a type or promote an ineligible one. Strength is proportionate to the evidence: confirmed findings may trigger specific verification actions, possible explanations only investigation actions, insufficient evidence only data-collection actions.

## Considered Options

- **Free-form LLM recommendations.** Rejected: business advice such as pricing, staffing, promotions, or supplier changes is a judgment the evidence package cannot support, and fluent but unsupported advice is the failure mode most likely to mislead a manager. It also cannot be tested against ground truth.

## Consequences

- Recommendation correctness is independently testable: eligibility is checked deterministically, and the LLM's selection and wording are scored separately.
- The manager remains responsible for operational decisions. The catalog is extensible, but operational recommendations require new data, constraints, and evaluation before they are added.
