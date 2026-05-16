import json
import time
from contextlib import asynccontextmanager
from typing import Any

import redis
from fastapi import FastAPI, HTTPException

from app.config import get_settings


CONGESTION_RANK = {
    "SMOOTH": 0,
    "NORMAL": 1,
    "JAMMED": 2,
}

settings = get_settings()
redis_client = redis.Redis(
    host=settings.redis_host,
    port=settings.redis_port,
    decode_responses=True,
)


def wait_for_redis() -> None:
    while True:
        try:
            redis_client.ping()
            return
        except redis.RedisError as exc:
            print(f"Redis not ready yet: {exc}. Retrying in 2 seconds...", flush=True)
            time.sleep(2)


@asynccontextmanager
async def lifespan(app: FastAPI):
    wait_for_redis()
    yield


app = FastAPI(title="CCTV Distributed Processing MVP", lifespan=lifespan)


def read_road_status(road_id: str) -> dict[str, Any] | None:
    raw_status = redis_client.get(f"road:{road_id}")
    if raw_status is None:
        return None
    return json.loads(raw_status)


@app.get("/health")
def health() -> dict[str, str]:
    redis_client.ping()
    return {"status": "ok"}


@app.get("/roads/status")
def get_all_road_statuses() -> dict[str, Any]:
    road_ids = sorted(redis_client.smembers("roads"))
    statuses = [status for road_id in road_ids if (status := read_road_status(road_id))]
    return {"count": len(statuses), "roads": statuses}


@app.get("/roads/{road_id}")
def get_road_status(road_id: str) -> dict[str, Any]:
    status = read_road_status(road_id)
    if status is None:
        raise HTTPException(status_code=404, detail=f"No status found for {road_id}")
    return status


@app.get("/roads/{road_id}/recommend")
def recommend_road(road_id: str) -> dict[str, Any]:
    current = read_road_status(road_id)
    if current is None:
        raise HTTPException(status_code=404, detail=f"No status found for {road_id}")

    if current["congestionLevel"] != "JAMMED":
        return {
            "currentRoadId": road_id,
            "recommendedRoadId": road_id,
            "reason": "Current road is not jammed.",
            "current": current,
        }

    candidate_ids = ["road-b", "road-c"] if road_id == "road-a" else sorted(redis_client.smembers("roads") - {road_id})
    candidates = [status for candidate_id in candidate_ids if (status := read_road_status(candidate_id))]

    if not candidates:
        raise HTTPException(status_code=404, detail="No candidate roads are available yet.")

    recommendation = min(
        candidates,
        key=lambda status: (
            CONGESTION_RANK.get(status["congestionLevel"], 99),
            status["vehicleCount"],
            status["processingTimeMs"],
        ),
    )
    return {
        "currentRoadId": road_id,
        "recommendedRoadId": recommendation["roadId"],
        "reason": "Current road is jammed. Recommended the smoother available road.",
        "current": current,
        "recommendation": recommendation,
    }
