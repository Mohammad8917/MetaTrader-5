# Market-data requirements

The market-data domain owns normalized time-series concepts, identity, units, ordering, freshness, and validity invariants. The MetaTrader adapter owns terminal communication and translation into the domain contract. The persistence adapter owns storage mechanics.

Boundary validation distinguishes missing, stale, malformed, incomplete, and valid data. Data provenance and timestamps remain traceable. This document does not authorize terminal operations or implementation.
