from contextlib import asynccontextmanager

from fastapi import FastAPI
import uvicorn

from app.api import admin, auth, business
from app.db.session import SessionLocal
from app.services.seeds import seed_demo_data


@asynccontextmanager
async def lifespan(app: FastAPI):
    db = SessionLocal()
    try:
        seed_demo_data(db)
    finally:
        db.close()
    yield


app = FastAPI(title="Custom Auth API", lifespan=lifespan)
app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(business.router)


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok"}

if __name__ == "__main__":
    uvicorn.run('main:app',reload=True)
