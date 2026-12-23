"""Alembic comparte el motor y la configuración del backend."""

from alembic import context

from backend import database
from backend.tablas import Base

with database.motor.begin() as conn:
    schema = conn.dialect.identifier_preparer.quote(database.SCHEMA)
    conn.exec_driver_sql(f"CREATE SCHEMA IF NOT EXISTS {schema}")
    conn.exec_driver_sql(f"REVOKE ALL ON SCHEMA {schema} FROM PUBLIC")
    conn.exec_driver_sql(f"SET LOCAL search_path = {schema}, extensions, public")
    context.configure(
        connection=conn,
        target_metadata=Base.metadata,
        version_table_schema=database.SCHEMA,
    )
    with context.begin_transaction():
        context.run_migrations()
