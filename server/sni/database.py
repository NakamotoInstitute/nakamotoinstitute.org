import logging
from collections.abc import AsyncIterator
from contextlib import contextmanager
from typing import Annotated

from fastapi import Depends
from sqlalchemy import MetaData, create_engine
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import settings

engine_sync = create_engine(settings.SQLALCHEMY_DATABASE_URI)
SessionLocalSync = sessionmaker(autocommit=False, autoflush=False, bind=engine_sync)


async def get_session_factory() -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = create_async_engine(settings.SQLALCHEMY_DATABASE_URI, pool_pre_ping=True)
    try:
        yield async_sessionmaker(bind=engine, expire_on_commit=False)
    finally:
        await engine.dispose()


SessionFactory = Annotated[
    async_sessionmaker[AsyncSession],
    Depends(get_session_factory, scope="lifespan"),
]


async def get_db(session_factory: SessionFactory) -> AsyncIterator[AsyncSession]:
    async with session_factory() as session:
        yield session


@contextmanager
def session_scope():
    db_session = SessionLocalSync()
    try:
        yield db_session
        db_session.commit()
    except Exception as e:
        logging.error(f"Error during update: {e}")
        db_session.rollback()
        raise
    finally:
        db_session.close()


class Base(DeclarativeBase):
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(column_0_label)s",
            "uq": "uq_%(table_name)s_%(column_0_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
            "pk": "pk_%(table_name)s",
        }
    )
