from pathlib import Path

from alembic import context
from sqlmodel import SQLModel

from app.database import SQLITE, engine, url

if context.is_offline_mode():
    context.configure(
        url=url.render_as_string(hide_password=False), target_metadata=SQLModel.metadata, literal_binds=True,
    )
    with context.begin_transaction():
        context.run_migrations()
else:
    if SQLITE and url.database and url.database != ":memory:":
        Path(url.database).parent.mkdir(parents=True, exist_ok=True)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=SQLModel.metadata, render_as_batch=SQLITE)
        with context.begin_transaction():
            context.run_migrations()
