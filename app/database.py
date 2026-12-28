from pathlib import Path
from typing import Annotated

from fastapi import Depends
from sqlalchemy import event, text
from sqlalchemy.engine import make_url
from sqlmodel import Session, SQLModel, create_engine, select

from app.config import get_settings
from app.models import Dish

MENU = [
    (1, "Chai", 80, False, True),
    (2, "Naan", 40, False, True),
    (3, "Lassi", 150, False, True),
    (4, "Daal", 250, False, True),
    (5, "Biryani", 350, True, True),
    (6, "Seekh Kabab", 450, True, True),
    (7, "Karahi", 1200, True, True),
    (8, "Nihari", 900, True, False),
]


def database_url(value: str):
    url = make_url(value)
    if url.drivername in {"postgres", "postgresql"}:
        return url.set(drivername="postgresql+psycopg")
    return url


url = database_url(get_settings().database_url)
SQLITE = url.get_backend_name() == "sqlite"
engine = create_engine(
    url,
    pool_pre_ping=True,
    **({"connect_args": {"check_same_thread": False}} if SQLITE else {"pool_size": 5, "max_overflow": 5}),
)

if SQLITE:
    @event.listens_for(engine, "connect")
    def configure_sqlite(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")


def init_db() -> None:
    if SQLITE:
        if url.database and url.database != ":memory:":
            Path(url.database).parent.mkdir(parents=True, exist_ok=True)
        SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        if not SQLITE:
            session.execute(text("SELECT pg_advisory_xact_lock(42003)"))
        if session.exec(select(Dish.id).limit(1)).first() is None:
            for dish_id, name, price, spicy, available in MENU:
                session.add(Dish(id=dish_id, name=name, price=price, spicy=spicy, available=available))
            session.flush()
            if not SQLITE:
                session.execute(text("SELECT setval(pg_get_serial_sequence('dish', 'id'), (SELECT max(id) FROM dish))"))
        session.commit()


def get_session():
    with Session(engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session, scope="function")]
