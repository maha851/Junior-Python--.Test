from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI

from app.api import admin, auth, business
from app.db.session import SessionLocal
from app.services.seeds import seed_demo_data


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with SessionLocal() as db:
        await seed_demo_data(db)
    yield


app = FastAPI(title="Auth API", lifespan=lifespan)

app.include_router(auth.router)
app.include_router(admin.public_router)
app.include_router(admin.router)
app.include_router(business.router)


@app.get("/health")
async def health():
    return {"status": "ok"}


if __name__ == "__main__":
    uvicorn.run("app.main:app", reload=True)
