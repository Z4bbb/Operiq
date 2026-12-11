"""Operiq: Milestone 1 vertical slice.

Pipeline: synthetic dataset -> conformance validation -> weekly net sales ->
statistical deviation detector -> evidence package -> deterministic template report.

Business rules live in this package's pure-Python modules; the optional
PostgreSQL persistence layer is isolated in ``operiq.db``.
"""

__version__ = "0.1.0"
