#!/bin/sh
set -eu

mkdir -p "${UPLOAD_DIR:-/storage/uploads}" \
         "${TEMP_DIR:-/storage/temp}" \
         "${OUTPUT_DIR:-/storage/outputs}"

check_binary() {
    if command -v "$1" >/dev/null 2>&1; then
        echo "$1 found."
    else
        echo "WARNING: $1 is missing. Use the web UI 'Download FFmpeg' button or mount binaries and set FFMPEG_PATH/FFPROBE_PATH." >&2
    fi
}

check_binary "${FFMPEG_PATH:-ffmpeg}"
check_binary "${FFPROBE_PATH:-ffprobe}"

LOG_LEVEL=info
case "$(printf '%s' "${DEBUG:-false}" | tr '[:upper:]' '[:lower:]')" in
    true|1|yes|on) LOG_LEVEL=debug ;;
esac

exec uvicorn video_transcoder.api.main:app \
    --host 0.0.0.0 \
    --port "${PORT:-8000}" \
    --workers 1 \
    --log-level "$LOG_LEVEL" \
    --proxy-headers
