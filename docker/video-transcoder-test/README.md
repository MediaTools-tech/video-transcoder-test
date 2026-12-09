# Video Transcoder Docker Image

The Docker image runs the headless FastAPI service and web UI. It uses the same
`src/video_transcoder/core` engine as the desktop/PyInstaller build, so codec,
audio, container, and FFmpeg behavior stay consistent between both delivery
formats.

## Quick start

The workflow publishes `ghcr.io/mediatools-tech/video-transcoder-test` and, when
`DOCKERHUB_USERNAME`/`DOCKERHUB_TOKEN` are configured, the same image on Docker
Hub. Branch pushes get branch and commit tags; `main` also gets `latest` and a
version tag. A newly created GHCR package is private by default; change its
visibility in the package settings if anonymous pulls are required.

Pull the published image:

```bash
docker pull mediatools-tech/video-transcoder-test:latest
```

Run it with persistent storage:

```bash
mkdir -p storage/uploads storage/outputs storage/temp
docker run --rm -p 8000:8000 \
  -v "$(pwd)/storage:/storage" \
  mediatools-tech/video-transcoder-test:latest
```

Open <http://localhost:8000>. API documentation is at
<http://localhost:8000/docs> and <http://localhost:8000/redoc>.

On first run the web UI should show `FFmpeg: Missing`; use **Download FFmpeg**
or provide mounted binaries as described below.

## Build locally

From the repository root:

```bash
docker build \
  -f docker/video-transcoder-test/Dockerfile \
  -t video-transcoder-test:local \
  .
```

Or use Compose from this directory:

```bash
docker compose up --build
```

The Compose file builds from the repository root so the image always contains
the current `src/video_transcoder` code. No `.env` file is required; set any
overrides in your shell (Compose also reads a local `.env` for variable
substitution if present).

## Configuration

| Variable | Default | Description |
| --- | --- | --- |
| `PORT` | `8000` | Container HTTP port |
| `HOST_PORT` | `8000` | Host port used by Compose |
| `DEBUG` | `false` | Enable debug mode |
| `MAX_CONCURRENT_JOBS` | `1` | Number of simultaneous FFmpeg jobs (keep at `1` for pause/resume support) |
| `UPLOAD_DIR` | `/storage/uploads` | Uploaded source files |
| `TEMP_DIR` | `/storage/temp` | In-progress transcode files |
| `OUTPUT_DIR` | `/storage/outputs` | Finished outputs |
| `FFMPEG_PATH` | `ffmpeg` | FFmpeg executable; downloaded binaries are found via `PATH` |
| `FFPROBE_PATH` | `ffprobe` | FFprobe executable; downloaded binaries are found via `PATH` |
| `FFMPEG_INSTALL_DIR` | `/storage/bin` | Persistent directory for UI-triggered FFmpeg downloads |
| `CORS_ORIGINS` | `*` | Comma-separated allowed origins |

## Storage and permissions

The container runs as UID/GID `1000`. When bind-mounting a host directory on
Linux, make it writable by that user:

```bash
mkdir -p storage/uploads storage/outputs storage/temp
sudo chown -R 1000:1000 storage
```

On Docker Desktop for Windows/macOS, the default bind mount normally works
without this step.

## Operational notes

- Jobs are stored in memory. The entrypoint intentionally runs **one** Uvicorn
  worker; scaling to multiple workers or replicas requires shared job/storage
  state first.
- Uploaded, temporary, and output files live under `/storage`. Mount it as a
  volume to keep results after the container is replaced. Jobs and files stay
  until removed through the web UI's **Delete** action,
  `DELETE /api/jobs/{job_id}`, or clearing the volume. Deleting a job does not
  remove a copy already downloaded to the user's computer.
- Uploads are streamed to disk without an application-level size limit. Make
  sure the mounted storage has enough free space.
- FFmpeg and FFprobe are intentionally **not bundled** in the image because
  the pinned builds are GPL-licensed. The web UI shows `FFmpeg: Missing` until
  they are available. If missing, **Download FFmpeg** fetches the pinned Linux
  build into `FFMPEG_INSTALL_DIR` (`/storage/bin` by default), verifies its
  SHA-256 checksum, and makes it available on the container `PATH`. The download
  is user-triggered and stored in the `/storage` volume, so it survives container
  replacement. You are responsible for complying with FFmpeg's GPL license when
  using that option.
- To use existing system binaries instead, mount them and set
  `FFMPEG_PATH`/`FFPROBE_PATH`. For example:
  `-v /host/ffmpeg-bin:/opt/ffmpeg:ro -e FFMPEG_PATH=/opt/ffmpeg/ffmpeg -e FFPROBE_PATH=/opt/ffmpeg/ffprobe`.
- `GET /api/ffmpeg/status` reports availability and download progress;
  `POST /api/ffmpeg/download` starts the user-triggered installation.
- The Docker `HEALTHCHECK` uses `/api/health` so the UI remains reachable while
  FFmpeg is missing. Use `/api/readiness` when an orchestrator must wait for
  FFmpeg/FFprobe before sending traffic; it returns `503` until they exist.
- The image exposes `/api/health` and `/api/readiness` for container and
  orchestrator health checks.
- The service has no authentication. Expose it only on a trusted network or
  put an authenticating reverse proxy in front of it.

## Tests

```bash
python -m pip install -e ".[api,test]"
PYTHONPATH=src python -m unittest tests.test_api -v
```
