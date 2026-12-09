import asyncio
import os
from datetime import datetime, timezone

from fastapi import APIRouter, Response

from video_transcoder.api.config import settings
from video_transcoder.api.models import HealthResponse, ReadinessResponse
from video_transcoder.api.services.binaries import binary_status

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    (ffmpeg_available, ffmpeg_version), (ffprobe_available, _) = await asyncio.gather(
        asyncio.to_thread(binary_status, settings.ffmpeg_path),
        asyncio.to_thread(binary_status, settings.ffprobe_path),
    )
    healthy = ffmpeg_available and ffprobe_available
    return HealthResponse(
        status="healthy" if healthy else "degraded",
        timestamp=datetime.now(timezone.utc),
        ffmpeg_available=ffmpeg_available,
        ffprobe_available=ffprobe_available,
        ffmpeg_version=ffmpeg_version,
    )


@router.get("/readiness", response_model=ReadinessResponse)
async def readiness_check(response: Response) -> ReadinessResponse:
    (ffmpeg_available, _), (ffprobe_available, _) = await asyncio.gather(
        asyncio.to_thread(binary_status, settings.ffmpeg_path),
        asyncio.to_thread(binary_status, settings.ffprobe_path),
    )
    checks = {
        "uploads_dir": settings.upload_dir.is_dir() and os.access(settings.upload_dir, os.W_OK),
        "outputs_dir": settings.output_dir.is_dir() and os.access(settings.output_dir, os.W_OK),
        "temp_dir": settings.temp_dir.is_dir() and os.access(settings.temp_dir, os.W_OK),
        "ffmpeg": ffmpeg_available,
        "ffprobe": ffprobe_available,
    }
    ready = all(checks.values())
    if not ready:
        response.status_code = 503
    return ReadinessResponse(ready=ready, checks=checks)
