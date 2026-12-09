import asyncio

from fastapi import APIRouter, HTTPException

from video_transcoder.api.config import settings
from video_transcoder.api.models import FFmpegStatusResponse
from video_transcoder.api.services.binaries import binary_status
from video_transcoder.api.services.ffmpeg_installer import (
    FFmpegInstallBusy,
    FFmpegInstallUnsupported,
    ffmpeg_installer,
)

router = APIRouter()


async def _build_status() -> FFmpegStatusResponse:
    (ffmpeg_available, ffmpeg_version), (ffprobe_available, _) = await asyncio.gather(
        asyncio.to_thread(binary_status, settings.ffmpeg_path),
        asyncio.to_thread(binary_status, settings.ffprobe_path),
    )
    install_state = ffmpeg_installer.status()
    return FFmpegStatusResponse(
        ffmpeg_available=ffmpeg_available,
        ffprobe_available=ffprobe_available,
        ffmpeg_version=ffmpeg_version,
        **install_state,
    )


@router.get("/status", response_model=FFmpegStatusResponse)
async def ffmpeg_status() -> FFmpegStatusResponse:
    return await _build_status()


@router.post("/download", response_model=FFmpegStatusResponse, status_code=202)
async def download_ffmpeg() -> FFmpegStatusResponse:
    current = await _build_status()
    if current.ffmpeg_available and current.ffprobe_available:
        raise HTTPException(
            status_code=409,
            detail="FFmpeg and FFprobe are already available",
        )

    try:
        ffmpeg_installer.start_download()
    except FFmpegInstallBusy as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except FFmpegInstallUnsupported as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return await _build_status()
