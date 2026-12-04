"""Persistence interface for durable domain records.

Responsibility: create, retrieve, update, and delete persisted domain records through
the database boundary. It does not own connection lifecycle, schema migrations,
checkpoint policy, or integrity evaluation.
Version: v1.00
Python: 3.13.17+
Status: Responsibility definition only; implementation pending.
"""