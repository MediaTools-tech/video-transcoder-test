# MediaTools Video Transcoder

A powerful desktop application for batch video transcoding on Windows and Linux, powered by FFmpeg.

## Table of Contents

- [About](#about)
- [What's New in v1.0.0](#whats-new-in-v100)
- [Features](#features)
- [System Requirements](#system-requirements)
- [Installation](#installation)
- [Quick Start](#quick-start)
- [Command-Line Usage](#command-line-usage)
- [Dependencies and Third-Party Licensing](#dependencies-and-third-party-licensing)
- [Support](#support)
- [License](#license)
- [Legal Disclaimer](#️-legal-disclaimer)
- [Credits](#credits)

## About

MediaTools Video Transcoder is a streamlined GUI for FFmpeg that simplifies complex video conversion tasks. Whether you need to shrink file sizes, change formats for device compatibility, or apply professional sharpening filters, this tool provides a robust and intuitive interface for high-quality results.

![](./docs/images/transcoder_screenshot.png)

- **Enhanced Queue Management**: New right-click context menu with **"Enqueue Again"** for Done/Error items.
- **Intelligent Logic**: Smart duplicate file detection and collision handling.
- **Pause, Resume & Cancel**: **PAUSE** suspends the active FFmpeg process without restarting it; **START/RESUME CONVERSION** continues from the same point while the app remains open. **CANCEL** stops the batch and deletes its partial output.
- **Dynamic CRF Labels**: The quality dropdown now shows actual CRF values specifically matched to each video codec (e.g., AV1 shows CRF-34).
- **Robust Audio Copy**: Improved mapping system ensuring original audio can be copied across more container formats with smart fallbacks.
- **Bug Fixes**: Resolved `ui_callback` errors and improved FFmpeg command transparency with console logging.

## Features

### Advanced Transcoding

- **Multiple Codec Support**: H.264, H.265 (HEVC), AV1 (SVT-AV1), and VP9.
- **Universal Containers**: MP4, MKV, AVI, WebM, and MOV.
- **Audio Logic**: Robust "Copy Original" mode with mapping support and intelligent fallbacks.
- **Professional Filters**: Integrated sharpening filters (Unsharp, CAS) for enhanced visual clarity.
- **CRF Control**: Codec-aware dynamic labels for Standard, Best, or Low quality presets.

### Intelligent Workflow

- **Batch Processing**: Add individual files or entire folders with recursive scanning.
- **Video-Only Inputs**: Shared extension validation across the GUI, CLI, and API; audio-only files are rejected after probing.
- **Queue Persistence**: Remembers your pending tasks and settings across sessions.
- **Output Management**: Automatic collision handling (e.g., `_1`, `_2`) without overwriting original files.
- **Interactive UI**: Drag-and-drop feeling with right-click queue management.

## System Requirements

- **Supported operating systems**: Windows 10/11 and Linux (Ubuntu 20.04+)
- **macOS**: The macOS code path exists but is currently untested and not supported
- **Dependencies**:
  - `FFmpeg` (automatically managed by the application)

## Installation

1. Download the latest release for your platform.
2. Run the executable file:
   - **Windows**: `mt-vtr.exe`
   - **Linux**: `mt-vtr` (make it executable with `chmod +x mt-vtr`)
3. The application will automatically check for FFmpeg and offer to download it on the first run.

## Quick Start

1. Launch MediaTools Video Transcoder.
2. Click **+ Add Files** or **+ Add Folder** to populate your queue.
3. Select your desired **Video Codec**, **Container**, and **Resolution**.
4. Click **START/RESUME CONVERSION**. Use **PAUSE** to suspend the current job, then **START/RESUME CONVERSION** to continue. Use **CANCEL** to stop the batch or **EXIT** to close the app.
5. Your files will be saved to the configured output directory (Browse to change).

## Command-Line Usage

Run the application without arguments to open the GUI. Pass arguments for
headless transcoding:

```bash
mt-vtr.exe                         # Windows: GUI
./mt-vtr                           # Linux: GUI

mt-vtr.exe -help                   # show help
mt-vtr.exe -i input.mp4            # transcode using factory defaults
mt-vtr.exe -i input.mp4 -o output  # choose output directory
mt-vtr.exe -i a.mp4 -i b.mp4       # transcode multiple files
mt-vtr.exe -i input.mp4 --use-saved-settings  # reuse GUI last-used settings
```

From a source checkout:

```bash
PYTHONPATH=src python3 -m video_transcoder -help
PYTHONPATH=src python3 -m video_transcoder -i input.mp4
```

After `pip install -e .`, the `video-transcoder-test` console command is also
available. The project uses the usual Python naming convention: the
distribution/console command is `video-transcoder-test`, while the import package is
`video_transcoder` because Python module names cannot contain hyphens.

CLI mode never opens Tk windows. FFmpeg update checks and queue prompts are
GUI-only; if FFmpeg is missing, the CLI prints an error unless you authorize a
download with `--download-ffmpeg`. Existing output files receive unique names
instead of prompting.

CLI transcoding uses factory defaults unless options override them; add
`--use-saved-settings` to reuse the GUI's last-used codec/container/quality
choices. The default output directory comes from the app settings. Packaged
builds write outputs to a `transcoded` folder next to `mt-vtr` when that
location is writable. Otherwise they fall back to the per-user directory, for
example `%LOCALAPPDATA%\MediaTools\Video Transcoder\transcoded` on Windows or
`~/.local/share/MediaTools/Video Transcoder/transcoded` on Linux. Choosing an
output folder in the GUI overrides this default and is saved for later runs.

The portable onedir folder is fully portable when `_internal/portable.flag`
exists. In that mode settings, the queue, and downloaded FFmpeg binaries live
under `_internal/data` and `_internal/bin`; no AppData/Local directory is
created. The onefile executable does not use this mode because its `_internal`
bundle is temporary, so it keeps settings in the per-user data directory.

<!-- TODO: document the Docker/API layer and the development workflow. -->

## Dependencies and Third-Party Licensing

This application uses:

- **FFmpeg**: Media processing engine ([https://ffmpeg.org](https://ffmpeg.org))
- **FFprobe**: Media inspection tool distributed with FFmpeg

The application source code is MIT-licensed. FFmpeg and FFprobe are separate
third-party programs and are not covered by this project's MIT license.

The application can download platform builds automatically:

| Platform | Download source | License |
| --- | --- | --- |
| Windows | Gyan.dev `ffmpeg-8.0-full_build.zip` | GPLv3 |
| Linux | johnvansickle.com `ffmpeg-7.0.2-amd64-static.tar.xz` | GPLv3 |
| macOS | evermeet.cx `ffmpeg-8.0.zip` | GPLv3 |

These builds are GPLv3 because they include GPL components such as x264 and
x265. The download URLs are pinned to specific archives and the application
verifies each archive's SHA-256 checksum before extraction. The macOS path is
present in the code but is not currently tested or supported. Downloaded
binaries are stored in the local `bin/` directory and are not part of this
repository.

The Docker/API image does **not** bundle FFmpeg or FFprobe, because the pinned
builds are GPL-licensed. The web UI reports `FFmpeg: Missing` and offers a
user-triggered download into persistent storage (`/storage/bin` by default).
That download is verified by SHA-256 and added to the container `PATH`. You can
instead mount system-provided binaries and set `FFMPEG_PATH`/`FFPROBE_PATH`.
See `docker/video-transcoder-test/README.md` for deployment details.

If you redistribute this application together with FFmpeg/FFprobe, or
distribute a Docker image containing FFmpeg, you are responsible for complying
with FFmpeg's license, including providing the applicable license text and
source-code availability. If you only use the application locally, the MIT
license still applies to this project's source code.

FFmpeg licensing information: [https://ffmpeg.org/legal.html](https://ffmpeg.org/legal.html).

## Support

For issues, questions, or feature requests:

- **GitHub Issues**: [https://github.com/MediaTools-tech/mediatools/issues](https://github.com/MediaTools-tech/mediatools/issues)

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details. The MIT license applies only to this project's original source code. FFmpeg and FFprobe are separate third-party components under their own licenses; see [Dependencies and Third-Party Licensing](#dependencies-and-third-party-licensing).

## ⚠️ Legal Disclaimer

This software is a GUI tool for FFmpeg. Users are solely responsible for ensuring they have the legal right to transcode and distribute the media files processed by this application, and for complying with FFmpeg's license when redistributing FFmpeg, FFprobe, or images containing them.

## Credits

---

**Version**: 1.0.0  
Copyright (c) 2026 MediaTools. All rights reserved.
