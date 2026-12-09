from fastapi import FastAPI, Depends

from sqlalchemy import text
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
