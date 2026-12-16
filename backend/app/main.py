from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException, Query

from emissions.carbon import carbon_lifespan, carbon_status
from emissions.carbon_report import SummaryMode, get_carbon_summary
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


@app.get("/api/v1/carbon", tags=["carbon"])
def carbon_status_read() -> dict[str, Any]:
    return dict(carbon_status)


@app.get("/api/v1/carbon/summary", tags=["carbon"])
def carbon_summary_read(
    mode: SummaryMode = Query(
        default="latest",
        description=(
            "Read the latest completed run or the cumulative summary in the "
            "first CSV data row."
        ),
    ),
) -> dict[str, object]:
    try:
        return get_carbon_summary(mode)
    except FileNotFoundError as error:
        raise HTTPException(
            status_code=404,
            detail="No CodeCarbon CSV report is available yet.",
        ) from error
