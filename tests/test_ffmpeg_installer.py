import threading
import unittest

try:
    from video_transcoder.api.services.ffmpeg_installer import (
        FFmpegInstallBusy,
        FFmpegInstaller,
    )

    HAS_API = True
except ImportError:
    HAS_API = False


@unittest.skipUnless(HAS_API, "API extras are not installed")
class FFmpegInstallerTest(unittest.TestCase):
    def test_successful_download_updates_state(self):
        installer = FFmpegInstaller()

        def fake_download(progress_callback=None):
            if progress_callback:
                progress_callback(50, "Halfway")

        installer._tool.download_and_extract = fake_download
        state = installer.start_download()
        self.assertTrue(state["download_in_progress"])

        installer._thread.join(timeout=2)
        final = installer.status()
        self.assertFalse(final["download_in_progress"])
        self.assertEqual(final["download_progress"], 100)
        self.assertIsNone(final["download_error"])
        self.assertEqual(final["download_message"], "FFmpeg installed")

    def test_failed_download_records_error(self):
        installer = FFmpegInstaller()

        def fake_download(progress_callback=None):
            raise RuntimeError("network failed")

        installer._tool.download_and_extract = fake_download
        installer.start_download()
        installer._thread.join(timeout=2)

        final = installer.status()
        self.assertFalse(final["download_in_progress"])
        self.assertEqual(final["download_error"], "network failed")
        self.assertEqual(final["download_message"], "FFmpeg download failed")

    def test_start_is_single_flight(self):
        installer = FFmpegInstaller()
        release = threading.Event()

        def blocking_download(progress_callback=None):
            release.wait(timeout=2)

        installer._tool.download_and_extract = blocking_download
        installer.start_download()

        with self.assertRaises(FFmpegInstallBusy):
            installer.start_download()

        release.set()
        installer._thread.join(timeout=2)
        self.assertFalse(installer.status()["download_in_progress"])

    def test_install_dir_is_reported(self):
        installer = FFmpegInstaller()
        status = installer.status()
        self.assertTrue(status["install_dir"])
        self.assertIsInstance(status["download_supported"], bool)


if __name__ == "__main__":
    unittest.main()
