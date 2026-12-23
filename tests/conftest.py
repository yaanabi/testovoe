import os
import uuid

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.database import get_session, normalize_url
from app.main import app
from app.models import Base


TEST_DATABASE_URL = os.getenv(
    'TEST_DATABASE_URL',
    'postgresql+asyncpg://workouts:workouts_dev@localhost:5432/workouts_test',
)


@pytest_asyncio.fixture
async def client():
    url = normalize_url(TEST_DATABASE_URL)

    if make_url(url).database != 'workouts_test':
        raise RuntimeError(
            'Интеграционные тесты разрешено запускать '
            'только на базе данных workouts_test'
        )

    schema = 'test_' + uuid.uuid4().hex

    admin = create_async_engine(url)

    async with admin.begin() as conn:
        await conn.execute(text(f'CREATE SCHEMA {schema}'))

    engine = create_async_engine(
        url,
        connect_args={
            'server_settings': {
                'search_path': schema,
            },
        },
    )

    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        factory = async_sessionmaker(
            engine,
            expire_on_commit=False,
        )

        async def override():
            async with factory() as session:
                yield session

        app.dependency_overrides[get_session] = override

        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url='http://test',
        ) as client:
            yield client

    finally:
        app.dependency_overrides.clear()

        await engine.dispose()

        async with admin.begin() as conn:
            await conn.execute(
                text(f'DROP SCHEMA {schema} CASCADE')
            )

        await admin.dispose()


def pytest_runtest_setup(item):
    if item.config.pluginmanager.hasplugin('allure_pytest'):
        import allure

        allure.dynamic.feature(
            'Unit'
            if item.path.name == 'test_services.py'
            else 'API integration'
        )
        allure.dynamic.title(item.name)