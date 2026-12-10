from datetime import datetime, UTC

import pytest

from sqlalchemy import func, select

from app.db.models import Monitor, CheckResult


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


@pytest.mark.asyncio
async def test_list_monitors_supports_pagination(client, db_session):
    monitors = [
        Monitor(name='Example_1', url='https://example-1.com'),
        Monitor(name='Example_2', url='https://example-2.com'),
        Monitor(name='Example_3', url='https://example-3.com'),
    ]

    db_session.add_all(monitors)
    await db_session.flush()

    response = await client.get(
        '/monitors',
        params={'limit': 1, 'offset': 1}
    )

    assert response.status_code == 200

    assert [item['id'] for item in response.json()] == [monitors[1].id]


@pytest.mark.asyncio
@pytest.mark.parametrize("is_enabled", [True, False])
async def test_list_monitors_filters_by_enabled_state(
    client,
    db_session,
    is_enabled,
):
    monitors = [
        Monitor(name='Example_true', url='https://example-true.com', is_enabled=True),
        Monitor(name='Example_false', url='https://example-false.com', is_enabled=False),
    ]

    db_session.add_all(monitors)
    await db_session.flush()

    response = await client.get(
        '/monitors',
        params={'is_enabled': is_enabled},
    )

    assert response.status_code == 200

    expected_id = monitors[0].id if is_enabled else monitors[1].id

    assert [item["id"] for item in response.json()] == [expected_id]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    'q, expected_indexes',
    [
        ('api_main', [0]),
        ('alpha.example.com', [0]),
        ('BILLING', [1]),
        ('%', [1]),
        ('_', [0]),
        ('no-such-service', []),
        ('', [0, 1, 2]),
        (' ', [0, 1, 2]),
    ]
)
async def test_list_monitors_search(
        client,
        db_session,
        q,
        expected_indexes
):
    monitors = [
        Monitor(name="API_Main", url="https://alpha.example.com/health"),
        Monitor(name="Billing 100%", url="https://billing.example.com/ready"),
        Monitor(name="APIXMain", url="https://gamma.example.com/status"),
    ]
    db_session.add_all(monitors)
    await db_session.flush()

    response = await client.get('/monitors', params={'q': q})

    assert response.status_code == 200

    expected_ids = [monitors[index].id for index in expected_indexes]

    assert [item['id'] for item in response.json()] == expected_ids


@pytest.mark.asyncio
async def test_update_monitor_replaces_settings(client, db_session):
    monitor = Monitor(
        name='Before',
        url='https://before.example.com',
        interval_seconds=30,
        timeout_seconds=7,
        expected_status_code=204,
        is_enabled=True,
    )
    db_session.add(monitor)
    await db_session.flush()

    original_id = monitor.id

    response = await client.put(
        f'/monitors/{original_id}',
        json={
            'name': 'After',
            'url': 'https://after.example.com',
            'interval_seconds': 120,
            'is_enabled': False,
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data['id'] == original_id
    assert data['name'] == 'After'
    assert data['url'] == 'https://after.example.com/'
    assert data['interval_seconds'] == 120
    assert data['timeout_seconds'] == 5
    assert data['expected_status_code'] == 200
    assert data['is_enabled'] is False

    await db_session.refresh(monitor)

    assert monitor.id == original_id
    assert monitor.name == 'After'
    assert monitor.url == 'https://after.example.com/'
    assert monitor.interval_seconds == 120
    assert monitor.timeout_seconds == 5
    assert monitor.expected_status_code == 200
    assert monitor.is_enabled is False


@pytest.mark.asyncio
async def test_update_monitor_returns_404_for_missing_monitor(client, db_session):
    max_id = await db_session.scalar(func.max(Monitor.id))
    missing_id = (max_id or 0) + 1

    response = await client.put(
        f'/monitors/{missing_id}',
        json={
            'name': 'New',
            'url': 'https://new.example.com',
        }
    )

    assert response.status_code == 404
    assert response.json() == {'detail': 'Monitor not found'}


@pytest.mark.asyncio
async def test_update_monitor_rejects_invalid_data_without_changes(client, db_session):
    monitor = Monitor(
        name='Old',
        url='https://old.example.com',
    )
    db_session.add(monitor)
    await db_session.flush()

    response = await client.put(
        f'/monitors/{monitor.id}',
        json={
            'name': 'New',
            'url': 'https://new.example.com',
            'interval_seconds': 0,
        }
    )

    assert response.status_code == 422
    assert response.json()['detail'][0]['loc'] == ['body', 'interval_seconds']

    await db_session.refresh(monitor)

    assert monitor.name == 'Old'
    assert monitor.url == 'https://old.example.com'
    assert monitor.interval_seconds == 60


@pytest.mark.asyncio
async def test_delete_monitor_preserves_record_and_history(client, db_session):
    monitor = Monitor(
        name='Name',
        url='https://name.example.com',
    )
    db_session.add(monitor)
    await db_session.flush()

    check_result = CheckResult(
        monitor_id=monitor.id,
        finished_at=datetime.now(UTC),
        is_success=True,
        http_status=200,
        elapsed_ms=15.0,
        checked_url=monitor.url,
        expected_status_code=200,
    )
    db_session.add(check_result)
    await db_session.flush()

    original_id = monitor.id
    original_check_id = check_result.id

    response = await client.delete(f'/monitors/{original_id}')

    assert response.status_code == 204
    assert response.content == b''

    await db_session.refresh(monitor)
    await db_session.refresh(check_result)

    assert monitor.id == original_id
    assert monitor.deleted_at is not None
    assert monitor.is_enabled is False

    assert check_result.id == original_check_id
    assert check_result.monitor_id == original_id


@pytest.mark.asyncio
async def test_delete_monitor_returns_404_for_missing_monitor(client, db_session):
    max_id = await db_session.scalar(func.max(Monitor.id))
    missing_id = (max_id or 0) + 1

    response = await client.delete(f'/monitors/{missing_id}')

    assert response.status_code == 404
    assert response.json() == {'detail': 'Monitor not found'}


@pytest.mark.asyncio
async def test_delete_monitor_returns_404_when_already_deleted(client, db_session):
    monitor = Monitor(
        name='Name',
        url='https://name.example.com',
    )
    db_session.add(monitor)
    await db_session.flush()

    response = await client.delete(f'/monitors/{monitor.id}')

    assert response.status_code == 204
    assert response.content == b''

    await db_session.refresh(monitor)

    original_deleted_at = monitor.deleted_at

    response = await client.delete(f'/monitors/{monitor.id}')

    assert response.status_code == 404
    assert response.json() == {'detail': 'Monitor not found'}

    await db_session.refresh(monitor)

    assert monitor.deleted_at == original_deleted_at
    assert monitor.is_enabled is False


@pytest.mark.asyncio
@pytest.mark.parametrize('method', ['GET', 'PUT'])
async def test_deleted_monitor_is_unavailable(client, db_session, method):
    monitor = Monitor(
        name='Deleted',
        url='https://deleted.example.com',
        deleted_at=datetime.now(UTC),
        is_enabled=False,
    )
    db_session.add(monitor)
    await db_session.flush()

    if method == 'GET':
        response = await client.get(f'/monitors/{monitor.id}')

        assert response.status_code == 404
        assert response.json() == {'detail': 'Monitor not found'}
    elif method == 'PUT':
        response = await client.put(
            f'/monitors/{monitor.id}',
            json={
                'name': 'Restored',
                'url': 'https://restored.example.com',
            }
        )

        assert response.status_code == 404
        assert response.json() == {'detail': 'Monitor not found'}

    await db_session.refresh(monitor)

    assert monitor.name == 'Deleted'
    assert monitor.deleted_at is not None
    assert monitor.is_enabled is False


@pytest.mark.asyncio
async def test_list_monitors_excludes_deleted(client, db_session):
    monitors = [
        Monitor(
            name='Active',
            url='https://active.example.com',
            is_enabled=True,
        ),
        Monitor(
            name='Paused',
            url='https://paused.example.com',
            is_enabled=False,
        ),
        Monitor(
            name='Deleted',
            url='https://deleted.example.com',
            is_enabled=False,
            deleted_at=datetime.now(UTC),
        ),
    ]
    db_session.add_all(monitors)
    await db_session.flush()

    response = await client.get('/monitors')

    assert response.status_code == 200

    assert [item['id'] for item in response.json()] == [monitors[0].id, monitors[1].id]
