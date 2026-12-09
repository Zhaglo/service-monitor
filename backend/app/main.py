from datetime import datetime, UTC

from fastapi import FastAPI, Depends, Query, HTTPException, Response

from sqlalchemy import text, select, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Monitor
from app.db.session import get_db

from app.schemas.monitor import MonitorCreate, MonitorRead


app = FastAPI()


@app.get('/health')
def health():
    return {
        'status': 'ok',
    }


@app.get('/health/db')
async def health_db(session: AsyncSession = Depends(get_db)):
    await session.execute(text('SELECT 1'))
    return {'status': 'ok'}


@app.post('/monitors', response_model=MonitorRead, status_code=201)
async def create_monitor(
        payload: MonitorCreate,
        session: AsyncSession = Depends(get_db),
):
    data = payload.model_dump()
    data['url'] = str(payload.url)

    monitor = Monitor(**data)
    session.add(monitor)
    await session.commit()

    await session.refresh(monitor)

    return monitor


@app.get('/monitors', response_model=list[MonitorRead])
async def list_monitors(
        session: AsyncSession = Depends(get_db),
        limit: int = Query(default=20, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
        q: str | None = Query(default=None, max_length=255),
        is_enabled: bool | None = Query(default=None),
):
    query = select(Monitor).where(Monitor.deleted_at.is_(None))

    search = q.strip() if q is not None else ''

    if search:
        query = query.where(
            or_(
                Monitor.name.icontains(search, autoescape=True),
                Monitor.url.icontains(search, autoescape=True),
            )
        )

    if is_enabled is not None:
        query = query.where(Monitor.is_enabled == is_enabled)

    query = query.order_by(Monitor.id).offset(offset).limit(limit)

    result = await session.execute(query)

    return result.scalars().all()


@app.get('/monitors/{monitor_id}', response_model=MonitorRead)
async def get_monitor(
        monitor_id: int,
        session: AsyncSession = Depends(get_db),
):
    monitor = await session.get(Monitor, monitor_id)

    if monitor is None or monitor.deleted_at is not None:
        raise HTTPException(status_code=404, detail='Monitor not found')

    return monitor


@app.put('/monitors/{monitor_id}', response_model=MonitorRead)
async def update_monitor(
        monitor_id: int,
        payload: MonitorCreate,
        session: AsyncSession = Depends(get_db),
):
    monitor = await session.get(Monitor, monitor_id)

    if monitor is None or monitor.deleted_at is not None:
        raise HTTPException(status_code=404, detail='Monitor not found')

    data = payload.model_dump()
    data['url'] = str(payload.url)

    for field, value in data.items():
        setattr(monitor, field, value)

    await session.commit()

    await session.refresh(monitor)

    return monitor


@app.delete('/monitors/{monitor_id}', status_code=204)
async def delete_monitor(
        monitor_id: int,
        session: AsyncSession = Depends(get_db),
):
    monitor = await session.get(Monitor, monitor_id)

    if monitor is None or monitor.deleted_at is not None:
        raise HTTPException(status_code=404, detail='Monitor not found')

    monitor.deleted_at = datetime.now(UTC)
    monitor.is_enabled = False

    await session.commit()

    return Response(status_code=204)
