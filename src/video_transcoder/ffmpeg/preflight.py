"""Runtime checks for the FFmpeg features this application requires."""

import os
import re
import subprocess
from dataclasses import dataclass
from typing import Sequence


MINIMUM_VERSION = (6, 0)

REQUIRED_ENCODERS = (
    "aac",
    "ac3",
    "libx264",
    "libvpx-vp9",
    "libopus",
    "libmp3lame",
    "ass",
    "mov_text",
    "subrip",
    "webvtt",
)

REQUIRED_DECODERS = (
    "aac",
    "ac3",
    "h264",
    "vp9",
    "opus",
    "mp3",
    "ass",
    "mov_text",
    "subrip",
    "webvtt",
)

REQUIRED_FILTERS = (
    "loudnorm",
    "ebur128",
)

REQUIRED_MUXERS = (
    "mp4",
    "matroska",
    "webm",
    "null",
)


@dataclass(frozen=True)
class FFmpegRequirements:
    minimum_version: tuple[int, int] = MINIMUM_VERSION
    encoders: tuple[str, ...] = REQUIRED_ENCODERS
    decoders: tuple[str, ...] = REQUIRED_DECODERS
    filters: tuple[str, ...] = REQUIRED_FILTERS
    muxers: tuple[str, ...] = REQUIRED_MUXERS
    require_ffprobe: bool = True


DEFAULT_REQUIREMENTS = FFmpegRequirements()

_COMPONENT_RE = re.compile(r"^\s*\S+\s+([A-Za-z0-9_.-]+)")
_MUXER_RE = re.compile(r"^\s*[D ]?E\s+([A-Za-z0-9_.-]+)")
_VERSION_RE = re.compile(r"ffmpeg version\s+(?:n)?(\d+)\.(\d+)")


def _process_kwargs():
    kwargs = {"capture_output": True, "text": True}
    if os.name == "nt":
        kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    return kwargs


def _run(command: str, args: Sequence[str]) -> subprocess.CompletedProcess:
    return subprocess.run([command, *args], **_process_kwargs())


def _version_tuple(text: str) -> tuple[int, int] | None:
    match = _VERSION_RE.search(text or "")
    if not match:
        return None
    return int(match.group(1)), int(match.group(2))


def _list_capabilities(command: str, option: str, pattern: re.Pattern) -> set[str]:
    result = _run(command, ["-hide_banner", option])
    text = result.stdout or result.stderr
    if result.returncode != 0:
        raise RuntimeError(text.strip() or f"{command} {option} failed")

    names = set()
    for line in text.splitlines():
        match = pattern.match(line)
        if match:
            names.add(match.group(1))
    return names


def check_environment(
    ffmpeg_tool,
    requirements: FFmpegRequirements = DEFAULT_REQUIREMENTS,
) -> list[str]:
    """Return a list of human-readable problems with the FFmpeg environment."""
    issues: list[str] = []
    ffmpeg = ffmpeg_tool.get_ffmpeg_command()
    ffprobe = ffmpeg_tool.get_ffprobe_command()

    if requirements.require_ffprobe:
        try:
            result = _run(ffprobe, ["-version"])
            if result.returncode != 0:
                issues.append(f"ffprobe is not usable: {ffprobe}")
        except (OSError, subprocess.SubprocessError) as exc:
            issues.append(f"ffprobe is not available: {exc}")

    try:
        version_result = _run(ffmpeg, ["-version"])
    except (OSError, subprocess.SubprocessError) as exc:
        issues.append(f"ffmpeg is not available: {exc}")
        return issues

    if version_result.returncode != 0:
        issues.append(f"ffmpeg is not usable: {ffmpeg}")
        return issues

    version = _version_tuple(version_result.stdout or version_result.stderr)
    if version is None:
        issues.append(f"could not determine ffmpeg version from {ffmpeg}")
    elif version < requirements.minimum_version:
        minimum = ".".join(str(part) for part in requirements.minimum_version)
        issues.append(
            f"ffmpeg {version[0]}.{version[1]} is older than required {minimum}"
        )

    checks = (
        ("encoder", "-encoders", _COMPONENT_RE, requirements.encoders),
        ("decoder", "-decoders", _COMPONENT_RE, requirements.decoders),
        ("filter", "-filters", _COMPONENT_RE, requirements.filters),
        ("muxer", "-muxers", _MUXER_RE, requirements.muxers),
    )

    for kind, option, pattern, required in checks:
        try:
            available = _list_capabilities(ffmpeg, option, pattern)
        except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
            issues.append(f"could not check {kind} support: {exc}")
            continue

        for name in required:
            if name not in available:
                issues.append(f"missing {kind}: {name}")

    return issues
