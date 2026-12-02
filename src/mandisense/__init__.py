"""MandiSense — MP Mandi Price Intelligence.

Python ETL pipeline + SQLite warehouse over real Agmarknet mandi prices
(Directorate of Marketing & Inspection, Govt of India, via data.gov.in).

Data rule, always: real data only. No price is ever fabricated, estimated,
or imputed. Rows that fail validation are skipped and counted, never fixed
up silently. The source publishes no arrivals quantity, so
``arrivals_quintal`` is always NULL by design.
"""

__version__ = "0.1.0"
