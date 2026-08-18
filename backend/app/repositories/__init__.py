"""
Intentionally minimal. For this pass, services (see app/services/) query
SQLAlchemy directly rather than going through a separate repository layer --
with a single Postgres database and no alternate data sources to abstract
over, an extra repository indirection would mostly just forward calls
1:1 to the ORM session without adding real value. This package is kept as a
placeholder so future passes have an obvious place to add thin data-access
helpers if/when that trade-off changes (e.g. if query logic starts getting
duplicated across multiple services).
"""
