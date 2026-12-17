import logging

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from amt.core.db import leaked_connections

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/live", response_class=JSONResponse)
async def liveness() -> JSONResponse:
    # A leaked database connection never returns to the pool, only a restart frees it.
    leaked = leaked_connections()
    if leaked:
        logger.error(f"Liveness failed: {leaked} database connection(s) checked out for too long, likely leaked")
        return JSONResponse({"status": "error", "leaked_connections": leaked}, status_code=503)
    return JSONResponse({"status": "ok"})


@router.get("/ready", response_class=JSONResponse)
async def readiness() -> dict[str, str]:
    # todo(berry): Add database connection check
    return {"status": "ok"}
