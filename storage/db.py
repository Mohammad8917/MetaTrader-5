"""Database connection and transaction boundary.

Responsibility: create, provide, and release configured database connections and
transaction scopes. Schema evolution, record-level persistence, checkpoints, and
integrity policy belong to their dedicated modules.
Version: v1.00
Python: 3.13.17+
Status: Responsibility definition only; implementation pending.
"""