# Trailing-median baseline; systematic bias is reported, never applied

Expected net sales is the median of each weekday over the previous eight weeks, summed per branch. Spread is the scaled MAD of rolling-origin errors, which measures the method's own typical error. Systematic bias, the median of those errors, is reported and triggers a warning when material, but is never subtracted from expected net sales. We chose this because with about eight overlapping errors the bias estimate is as noisy as the signal, adjusting uses the same errors twice, and a correction would learn a real sustained decline as normal.

## Considered Options

- **Subtract the median error from the baseline.** Rejected for the reasons above, plus it makes the documented baseline no longer a plain median.
- **A forecasting model.** Deferred: it is added only if it measurably beats this baseline on a held-out world, including scenarios outside what the generator was designed around.

## Consequences

- Holidays, promotions, seasonality, and trend shifts are not handled. They are documented limitations and evaluation scenarios, and a persistent trend appears as reported bias.
- With too little history, or too few eligible errors, the system reports no reliable baseline instead of a comparison.
- The deviation multiplier, materiality percentage, and bias-warning threshold are provisional and set during evaluation. Other fallbacks are deferred to the spec.
