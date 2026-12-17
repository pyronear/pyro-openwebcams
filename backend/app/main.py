from contextlib import asynccontextmanager

from fastapi import FastAPI

from emissions.carbon import carbon_lifespan
from app.routers.webcams import router as webcams_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with carbon_lifespan():
        yield


app = FastAPI(
    title="Pyronear Open Webcams API",
    version="1.0.0",
    lifespan=lifespan,
)
app.include_router(webcams_router)


@app.get("/api/v1/health", tags=["health"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}
