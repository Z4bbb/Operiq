"""Versioned constants and analytics configuration.

``CONTRACT_VERSION`` identifies the subset of the data contract that Milestone 1
implements (sales and returns). ``AnalyticsConfig`` holds the detection
parameters. Parameters marked PROVISIONAL are not tuned: ADR-0004 says the
deviation multiple and the materiality percentage are set during evaluation on
the development world, so the values here are placeholders and every evidence
package records the configuration version that produced it.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

# 0.2.0: coverage declarations moved from the dataset header into batches (Q-S9).
CONTRACT_VERSION = "0.2.0-m1"

# The only data group implemented in Milestone 1.
SALES_AND_RETURNS = "sales_and_returns"
SUPPORTED_DATA_GROUPS = (SALES_AND_RETURNS,)

# ISO 4217 reserves XTS for testing. Milestone 1 uses one declared synthetic
# currency; currency handling in the contract itself is still unresolved.
SYNTHETIC_CURRENCY = "XTS"


@dataclass(frozen=True)
class AnalyticsConfig:
    version: str = "m1-provisional-1"

    # Decided (ADR-0004, Q4/Q5).
    baseline_weeks: int = 8
    mad_scale: Decimal = Decimal("1.4826")

    # PROVISIONAL: the number of most recent rolling-origin errors used for the
    # spread estimate. ADR-0004 requires "at least 8 eligible errors" but does
    # not say whether more are used when more history exists. Milestone 1 uses
    # exactly this many (the worked example in the design used 8).
    error_weeks: int = 8

    # PROVISIONAL: not tuned. Deviation is flagged only when BOTH hold.
    score_multiple: Decimal = Decimal("3")
    materiality_pct: Decimal = Decimal("0.05")

    currency: str = SYNTHETIC_CURRENCY

    @property
    def min_history_weeks(self) -> int:
        """Complete weeks required before the monitored week (baseline + errors)."""
        return self.baseline_weeks + self.error_weeks

    def as_dict(self) -> dict:
        return {
            "version": self.version,
            "baseline_weeks": self.baseline_weeks,
            "error_weeks": self.error_weeks,
            "min_history_weeks": self.min_history_weeks,
            "mad_scale": str(self.mad_scale),
            "score_multiple": str(self.score_multiple),
            "materiality_pct": str(self.materiality_pct),
            "currency": self.currency,
            "provisional": ["error_weeks", "score_multiple", "materiality_pct"],
        }


DEFAULT_CONFIG = AnalyticsConfig()
