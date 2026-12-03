from fastapi import FastAPI
from sqlalchemy import text

from app.db import SessionDep

app = FastAPI(title="Flagpost")


@app.get("/health")
async def health(session: SessionDep) -> dict[str, str]:
    await session.execute(text("SELECT 1"))
    return {"status": "ok", "database": "ok"}
