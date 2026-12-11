"""PostgreSQL persistence for the conformed dataset (optional; needs ``psycopg``).

STATUS: written, not yet executed against a real database (PostgreSQL is not
installed in the development environment). Nothing in this package runs unless
a caller explicitly passes it a connection.
"""

from .store import SCHEMA_PATH, apply_schema, persist_conformed, read_conformed

__all__ = ["SCHEMA_PATH", "apply_schema", "persist_conformed", "read_conformed"]
