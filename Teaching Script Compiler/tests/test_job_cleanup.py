import json
import os

from tsc_compiler.api import cleanup_jobs


def _job(path, status, file_name, age_s, now):
    path.write_text(json.dumps({"job_id": path.stem, "status": status, "file": file_name}), encoding="utf-8")
    os.utime(path, (now - age_s, now - age_s))


def test_cleanup_jobs_is_idempotent_and_keeps_running(tmp_path) -> None:
    jobs = tmp_path / "jobs"
    uploads = tmp_path / "uploads"
    jobs.mkdir()
    uploads.mkdir()
    now = 1_800_000_000
    (uploads / "old.jpg").write_bytes(b"x")
    (uploads / "running.jpg").write_bytes(b"x")
    _job(jobs / "old.json", "succeeded", "old.jpg", 90_000, now)
    _job(jobs / "running.json", "running", "running.jpg", 90_000, now)
    _job(jobs / "fresh.json", "failed", "fresh.jpg", 60, now)

    cleanup_jobs(jobs, uploads, retention_s=86_400, now=now)
    cleanup_jobs(jobs, uploads, retention_s=86_400, now=now)

    assert not (jobs / "old.json").exists()
    assert not (uploads / "old.jpg").exists()
    assert (jobs / "running.json").exists()
    assert (uploads / "running.jpg").exists()
    assert (jobs / "fresh.json").exists()
