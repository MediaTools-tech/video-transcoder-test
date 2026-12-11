import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

try:
    from video_transcoder.api.services import job_manager as job_manager_module

    HAS_API = True
except ImportError:
    job_manager_module = None
    HAS_API = False


class FakeRunner:
    first_started = threading.Event()
    second_started = threading.Event()
    release_first = threading.Event()
    release_second = threading.Event()
    started_names: list[str] = []
    started_lock = threading.Lock()

    def __init__(self, stop_event):
        self.stop_event = stop_event

    def cancel(self):
        self.stop_event.set()

    def run(self, input_path, output_path, options, progress_callback):
        name = Path(input_path).name
        with FakeRunner.started_lock:
            FakeRunner.started_names.append(name)

        progress_callback(10, "")
        if name == "first.mp4":
            FakeRunner.first_started.set()
            FakeRunner.release_first.wait(2)
        elif name == "second.mp4":
            FakeRunner.second_started.set()
            FakeRunner.release_second.wait(2)

        progress_callback(100, "")
        Path(output_path).write_bytes(b"transcoded")


@unittest.skipUnless(HAS_API, "API extras are not installed")
class JobManagerTests(unittest.TestCase):
    def setUp(self):
        FakeRunner.first_started.clear()
        FakeRunner.second_started.clear()
        FakeRunner.release_first.clear()
        FakeRunner.release_second.clear()
        FakeRunner.started_names = []

        self.temp_dir = tempfile.TemporaryDirectory()
        self.storage_dir = Path(self.temp_dir.name)
        (self.storage_dir / "output").mkdir()

        self.storage_patches = [
            patch.object(
                job_manager_module.storage,
                "temp_path",
                side_effect=lambda job_id, ext: self.storage_dir / f"{job_id}.{ext}",
            ),
            patch.object(
                job_manager_module.storage,
                "unique_output_path",
                side_effect=lambda filename, ext: (
                    self.storage_dir / "output" / f"{Path(filename).stem}.{ext}"
                ),
            ),
        ]
        for storage_patch in self.storage_patches:
            storage_patch.start()

        self.runner_patch = patch.object(
            job_manager_module, "TranscodeRunner", FakeRunner
        )
        self.runner_patch.start()
        self.manager = job_manager_module.JobManager()

    def tearDown(self):
        FakeRunner.release_first.set()
        FakeRunner.release_second.set()
        self.manager.shutdown()
        self.runner_patch.stop()
        for storage_patch in self.storage_patches:
            storage_patch.stop()
        self.temp_dir.cleanup()

    def wait_for_status(self, job_id, status, timeout=3.0):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            job = self.manager.get_job(job_id)
            if job and job["status"] == status:
                return job
            time.sleep(0.01)
        self.fail(f"Job {job_id} did not reach {status}")

    def create_job(self, job_id, filename):
        return self.manager.create_job(
            job_id=job_id,
            filename=filename,
            input_path=str(self.storage_dir / filename),
            options={},
        )

    def test_jobs_wait_for_start_and_run_in_fifo_order(self):
        first = self.create_job("first", "first.mp4")
        second = self.create_job("second", "second.mp4")

        self.assertEqual(first["status"], "queued")
        self.assertEqual(second["status"], "queued")

        started = self.manager.start_jobs()
        self.assertEqual(started["job_id"], "first")
        self.assertTrue(FakeRunner.first_started.wait(2))

        self.assertEqual(self.manager.start_jobs()["job_id"], "first")
        self.assertEqual(self.manager.get_job("first")["status"], "processing")
        self.assertEqual(self.manager.get_job("second")["status"], "queued")

        FakeRunner.release_first.set()
        self.assertTrue(FakeRunner.second_started.wait(2))
        self.assertEqual(self.manager.get_job("first")["status"], "completed")
        self.assertEqual(self.manager.get_job("second")["status"], "processing")

        FakeRunner.release_second.set()
        self.wait_for_status("second", "completed")
        self.assertEqual(FakeRunner.started_names, ["first.mp4", "second.mp4"])

    def test_start_without_pending_jobs_returns_none(self):
        self.assertIsNone(self.manager.start_jobs())

    def test_list_jobs_returns_oldest_first(self):
        self.create_job("first", "first.mp4")
        self.create_job("second", "second.mp4")

        jobs = self.manager.list_jobs()

        self.assertEqual([job["job_id"] for job in jobs], ["first", "second"])

    def test_cancel_pending_job_removes_it_from_fifo(self):
        self.create_job("first", "first.mp4")
        self.create_job("second", "second.mp4")

        self.manager.start_jobs()
        self.assertTrue(FakeRunner.first_started.wait(2))
        self.assertTrue(self.manager.cancel_job("second"))

        FakeRunner.release_first.set()
        self.wait_for_status("first", "completed")
        time.sleep(0.1)

        self.assertEqual(self.manager.get_job("second")["status"], "cancelled")
        self.assertFalse(FakeRunner.second_started.is_set())


if __name__ == "__main__":
    unittest.main()
