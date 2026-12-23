import os
from functools import lru_cache

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine


def normalize_url(url: str) -> str:
    if url.startswith(('postgres://', 'postgresql://')):
        return 'postgresql+asyncpg://' + url.split('://', 1)[1]
    return url


@lru_cache
def get_engine():
    return create_async_engine(normalize_url(os.environ['DATABASE_URL']), pool_pre_ping=True)


async def get_session():
    factory = async_sessionmaker(get_engine(), expire_on_commit=False)
    async with factory() as session:
        yield session
