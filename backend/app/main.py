from fastapi import FastAPI

from app.routers.webcams import router as webcams_router

app = FastAPI(title="Pyronear Open Webcams API", version="1.0.0")
app.include_router(webcams_router)


@app.get("/api/v1/health", tags=["health"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}
