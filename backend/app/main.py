from fastapi import FastAPI, Depends

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db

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
