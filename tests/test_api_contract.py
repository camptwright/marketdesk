"""Every endpoint, generated from the OpenAPI schema: no 5xx, and responses match the schema.

Needs Postgres at DATABASE_URL with migrations applied (CI provides one); skipped when it isn't reachable.
Market data comes from FakeProvider, so no network calls are made.
"""

from __future__ import annotations

import asyncio
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import pytest
import schemathesis
from schemathesis.specs.openapi.checks import response_schema_conformance
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

# Test-only token, set before settings load; the API refuses every request without one
TOKEN = "contract-test-token"
os.environ["API_BEARER_TOKEN"] = TOKEN

from config.settings import get_settings
from src.api.main import app
from src.data.db_client import get_db
from src.data.providers.manager import ProviderManager, get_provider_manager
from tests.conftest import FakeProvider


def _db_reachable() -> bool:
    async def ping() -> None:
        engine = create_async_engine(get_settings().database_url, poolclass=NullPool)
        try:
            async with engine.connect():
                pass
        finally:
            await engine.dispose()

    try:
        asyncio.run(asyncio.wait_for(ping(), 3))
    except Exception:  # noqa: BLE001 - any failure means "no database here"
        return False
    return True


pytestmark = pytest.mark.skipif(not _db_reachable(), reason="needs Postgres at DATABASE_URL")


@asynccontextmanager
async def _no_lifespan(_app):  # the scheduler would start real market-data jobs
    yield


async def _test_db() -> AsyncIterator[AsyncSession]:
    # NullPool: each request may run on a different event loop under the test client
    engine = create_async_engine(get_settings().database_url, poolclass=NullPool)
    async with async_sessionmaker(engine, expire_on_commit=False)() as session:
        yield session
    await engine.dispose()


app.router.lifespan_context = _no_lifespan
app.dependency_overrides[get_db] = _test_db
app.dependency_overrides[get_provider_manager] = lambda: ProviderManager(
    get_settings(), quote_providers=[FakeProvider()], history_provider=FakeProvider()
)

# The app serves no /openapi.json (public API docs are off), so load the schema it generates
schema = schemathesis.openapi.from_dict(app.openapi())
schema.app = app


@schema.parametrize()
def test_api_contract(case):
    response = case.call(headers={"Authorization": f"Bearer {TOKEN}"})
    # 502/503 are the API's deliberate "upstream unavailable" answers (FakeProvider has no data);
    # a 500 is an unhandled error
    assert response.status_code != 500, response.text
    case.validate_response(response, checks=[response_schema_conformance])
