import pytest

from sqlalchemy import text


@pytest.mark.asyncio
async def test_session_uses_test_database(db_session):
    result = await db_session.execute(text("SELECT current_database()"))

    assert result.scalar_one() == "monitor_test"
