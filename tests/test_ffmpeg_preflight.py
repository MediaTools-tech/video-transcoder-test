import os
import tempfile
import unittest
from pathlib import Path

from video_transcoder.ffmpeg.preflight import check_environment


class FakeTool:
    def __init__(self, ffmpeg, ffprobe):
        self._ffmpeg = str(ffmpeg)
        self._ffprobe = str(ffprobe)

    def get_ffmpeg_command(self):
        return self._ffmpeg

    def get_ffprobe_command(self):
        return self._ffprobe


def _script(version, missing):
    encoders = [
        "libx264",
        "aac",
        "ac3",
        "libvpx-vp9",
        "libopus",
        "libmp3lame",
        "ass",
        "mov_text",
        "subrip",
        "webvtt",
    ]
    decoders = [
        "h264",
        "aac",
        "ac3",
        "vp9",
        "opus",
        "mp3",
        "ass",
        "mov_text",
        "subrip",
        "webvtt",
    ]
    filters = ["loudnorm", "ebur128"]
    muxers = ["mp4", "matroska", "webm", "null"]

    lines = [
        "#!/usr/bin/env python3",
        "import sys",
        f"version = {version!r}",
        f"missing = {sorted(missing)!r}",
        "args = sys.argv[1:]",
        "if '-version' in args:",
        "    print(f'ffmpeg version {version}')",
        "    sys.exit(0)",
        "if '-encoders' in args:",
        "    print('Encoders:')",
        "    for name in " + repr(encoders) + ":",
        "        if name not in missing:",
        "            print(f' V..... {name} fake encoder')",
        "    sys.exit(0)",
        "if '-decoders' in args:",
        "    print('Decoders:')",
        "    for name in " + repr(decoders) + ":",
        "        if name not in missing:",
        "            print(f' V....D {name} fake decoder')",
        "    sys.exit(0)",
        "if '-filters' in args:",
        "    print('Filters:')",
        "    for name in " + repr(filters) + ":",
        "        if name not in missing:",
        "            print(f' TSC {name} fake filter')",
        "    sys.exit(0)",
        "if '-muxers' in args:",
        "    print('File formats:')",
        "    for name in " + repr(muxers) + ":",
        "        if name not in missing:",
        "            print(f'  E {name} fake muxer')",
        "    sys.exit(0)",
        "sys.exit(0)",
    ]
    return "\n".join(lines) + "\n"


def _ffprobe_script():
    return (
        "#!/usr/bin/env python3\n"
        "import sys\n"
        "if '-version' in sys.argv[1:]:\n"
        "    print('ffprobe version 8.0')\n"
        "sys.exit(0)\n"
    )


@unittest.skipUnless(os.name == "posix", "POSIX fake binaries")
class FFmpegPreflightTest(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.root = Path(self.temp_dir.name)

    def _tool(self, version="8.0", missing=(), ffprobe=True):
        ffmpeg = self.root / "ffmpeg"
        ffmpeg.write_text(_script(version, set(missing)), encoding="utf-8")
        ffmpeg.chmod(0o755)

        if ffprobe:
            probe = self.root / "ffprobe"
            probe.write_text(_ffprobe_script(), encoding="utf-8")
            probe.chmod(0o755)
        else:
            probe = self.root / "missing-ffprobe"

        return FakeTool(ffmpeg, probe)

    def test_complete_environment_passes(self):
        self.assertEqual(check_environment(self._tool()), [])

    def test_old_version_is_reported(self):
        issues = check_environment(self._tool(version="5.1"))
        self.assertTrue(any("older than required 6.0" in issue for issue in issues))

    def test_unparseable_version_is_reported(self):
        issues = check_environment(self._tool(version="unknown"))
        self.assertTrue(any("could not determine" in issue for issue in issues))

    def test_missing_encoder_is_reported(self):
        issues = check_environment(self._tool(missing={"libx264"}))
        self.assertIn("missing encoder: libx264", issues)

    def test_missing_decoder_is_reported(self):
        issues = check_environment(self._tool(missing={"mov_text"}))
        self.assertIn("missing decoder: mov_text", issues)

    def test_missing_filter_is_reported(self):
        issues = check_environment(self._tool(missing={"loudnorm"}))
        self.assertIn("missing filter: loudnorm", issues)

    def test_missing_muxer_is_reported(self):
        issues = check_environment(self._tool(missing={"webm"}))
        self.assertIn("missing muxer: webm", issues)

    def test_missing_ffprobe_is_reported(self):
        issues = check_environment(self._tool(ffprobe=False))
        self.assertTrue(any("ffprobe" in issue for issue in issues))

    def test_missing_ffmpeg_is_reported(self):
        tool = FakeTool(self.root / "missing-ffmpeg", self.root / "missing-ffprobe")
        issues = check_environment(tool)
        self.assertTrue(any("ffmpeg is not available" in issue for issue in issues))


if __name__ == "__main__":
    unittest.main()
