"""whisper-guard decisions, driven through stub docker / nvidia-smi binaries.

Run: python3 -m pytest -q scripts/whisper-guard
"""
import os
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

SCRIPT = Path(__file__).with_name("whisper-guard.sh")

DOCKER_STUB = """#!/bin/bash
echo "$*" >> "$CALLS"
case "$1" in
  inspect) [ -n "$STATE" ] || exit 1
           case "$*" in *FinishedAt*) echo "$FINISHED" ;; *) echo "$STATE" ;; esac ;;
  exec) exit "$EXEC_RC" ;;
esac
"""
SMI_STUB = """#!/bin/bash
[ "$FREE" = dead ] && exit 9
echo "$FREE"
"""


def run(tmp_path, state="running", exec_rc=0, free="4700", down_min=0):
    for name, body in (("docker", DOCKER_STUB), ("nvidia-smi", SMI_STUB)):
        p = tmp_path / name
        p.write_text(body)
        p.chmod(0o755)
    calls = tmp_path / "calls"
    calls.touch()
    finished = datetime.now(timezone.utc) - timedelta(minutes=down_min)
    subprocess.run(
        ["bash", str(SCRIPT)], timeout=30,
        env={"PATH": f"{tmp_path}:{os.environ['PATH']}", "CALLS": str(calls),
             "STATE": state, "EXEC_RC": str(exec_rc), "FREE": free,
             "FINISHED": finished.isoformat(), "GUARD_RECHECK_S": "0"},
    )
    return [c.split()[0] for c in calls.read_text().splitlines()
            if c.split()[0] in ("start", "restart")]


def test_healthy_is_left_alone(tmp_path):
    assert run(tmp_path) == []


def test_lost_gpu_restarts_container(tmp_path):
    assert run(tmp_path, exec_rc=255) == ["restart"]


def test_lost_gpu_waits_while_something_else_fills_the_card(tmp_path):
    assert run(tmp_path, exec_rc=255, free="1200") == []


def test_host_gpu_fault_is_not_a_container_fault(tmp_path):
    assert run(tmp_path, exec_rc=255, free="dead") == []


def test_forgotten_stop_is_started_again(tmp_path):
    assert run(tmp_path, state="exited", down_min=45) == ["start"]


def test_recent_stop_is_respected(tmp_path):
    assert run(tmp_path, state="exited", down_min=5) == []


def test_stopped_for_a_game_stays_down_while_the_game_runs(tmp_path):
    assert run(tmp_path, state="exited", down_min=600, free="1200") == []


def test_missing_container_does_nothing(tmp_path):
    assert run(tmp_path, state="") == []
