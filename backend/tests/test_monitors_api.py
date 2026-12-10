import pytest

from sqlalchemy import func, select

from app.db.models import Monitor


@pytest.mark.asyncio
async def test_create_monitor(client, db_session):
    response = await client.post(
        "/monitors",
        json={
            "name": "Example",
            "url": "https://example.com",
        },
    )

    assert response.status_code == 201

    data = response.json()
    assert data["id"] > 0
    assert data["name"] == "Example"
    assert data["url"] == "https://example.com/"
    assert data["interval_seconds"] == 60
    assert data["is_enabled"] is True

    result = await db_session.execute(
        select(Monitor.name, Monitor.url).where(Monitor.id == data['id'])
    )

    row = result.one()

    assert row.name == 'Example'
    assert row.url == 'https://example.com/'


@pytest.mark.asyncio
async def test_create_monitor_rejects_zero_interval(client):
    response = await client.post(
        '/monitors',
        json={
            'name': 'Example',
            'url': 'https://example.com',
            'interval_seconds': 0,
        },
    )

    assert response.status_code == 422
    assert response.json()['detail'][0]['loc'] == ['body', 'interval_seconds']


@pytest.mark.asyncio
async def test_get_monitor_returns_existing_monitor(client, db_session):
    monitor = Monitor(
        name='Example',
        url='https://example.com',
    )
    db_session.add(monitor)
    await db_session.flush()

    response = await client.get(f'/monitors/{monitor.id}')

    assert response.status_code == 200

    data = response.json()
    assert data['id'] == monitor.id
    assert data['name'] == 'Example'
    assert data['url'] == 'https://example.com/'


@pytest.mark.asyncio
async def test_get_monitor_returns_404_for_missing_monitor(client, db_session):
    max_id = await db_session.scalar(
        select(func.max(Monitor.id))
    )
    missing_id = (max_id or 0) + 1

    response = await client.get(f'/monitors/{missing_id}')

    assert response.status_code == 404
    assert response.json() == {'detail': 'Monitor not found'}
