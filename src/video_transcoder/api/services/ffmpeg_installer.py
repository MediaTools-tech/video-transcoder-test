import os
import threading
from pathlib import Path
from typing import Any

from video_transcoder.api.config import settings
from video_transcoder.ffmpeg.tool import FFmpegTool


class FFmpegInstallBusy(RuntimeError):
    """Raised when a download is already running."""


class FFmpegInstallUnsupported(RuntimeError):
    """Raised when the current platform has no pinned FFmpeg download."""


class _ToolSettings:
    """Adapter exposing the API install directory to FFmpegTool."""

    def __init__(self, install_dir: Path) -> None:
        self._install_dir = str(install_dir)

    def get(self, key: str, default: Any = None) -> Any:
        if key == "bin_dir":
            return self._install_dir
        return default


def ensure_ffmpeg_on_path() -> None:
    """Make downloaded FFmpeg binaries available to subprocess lookups."""
    install_dir = settings.ffmpeg_install_dir.expanduser().resolve()
    path_parts = os.environ.get("PATH", "").split(os.pathsep)
    install_value = str(install_dir)
    if install_value not in path_parts:
        os.environ["PATH"] = os.pathsep.join([install_value, *path_parts])


class FFmpegInstaller:
    """Single-flight background installer for the pinned FFmpeg archive."""

    def __init__(self) -> None:
        self._install_dir = settings.ffmpeg_install_dir.expanduser().resolve()
        self._tool = FFmpegTool(_ToolSettings(self._install_dir))
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None
        self._installing = False
        self._progress = 0
        self._message: str | None = None
        self._error: str | None = None

    @property
    def install_dir(self) -> Path:
        return self._install_dir

    def download_supported(self) -> bool:
        return bool(self._tool.get_ffmpeg_latest_url())

    def status(self) -> dict[str, Any]:
        with self._lock:
            return {
                "install_dir": str(self._install_dir),
                "download_supported": self.download_supported(),
                "download_in_progress": self._installing,
                "download_progress": self._progress,
                "download_message": self._message,
                "download_error": self._error,
            }

    def start_download(self) -> dict[str, Any]:
        with self._lock:
            if self._installing:
                raise FFmpegInstallBusy("An FFmpeg download is already in progress")
            if not self.download_supported():
                raise FFmpegInstallUnsupported(
                    f"No FFmpeg download is configured for {self._tool.current_platform}"
                )

            self._installing = True
            self._progress = 0
            self._message = "Starting FFmpeg download..."
            self._error = None
            self._thread = threading.Thread(
                target=self._download_worker,
                name="ffmpeg-download",
                daemon=True,
            )
            self._thread.start()
            return {
                "install_dir": str(self._install_dir),
                "download_supported": True,
                "download_in_progress": True,
                "download_progress": self._progress,
                "download_message": self._message,
                "download_error": None,
            }

    def _set_progress(self, progress: float, message: str) -> None:
        with self._lock:
            self._progress = max(0, min(int(progress), 100))
            self._message = message

    def _download_worker(self) -> None:
        try:
            self._tool.download_and_extract(progress_callback=self._set_progress)
            ensure_ffmpeg_on_path()
        except Exception as exc:
            with self._lock:
                self._installing = False
                self._error = str(exc)
                self._message = "FFmpeg download failed"
            return

        with self._lock:
            self._installing = False
            self._progress = 100
            self._message = "FFmpeg installed"


ffmpeg_installer = FFmpegInstaller()
