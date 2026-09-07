"""Exercise the installed daemon command and module entry point."""

import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest


@pytest.mark.parametrize("module", [False, True], ids=["console-script", "module"])
def test_daemon_entrypoint(module, xdg_dirs):
    command = [sys.executable, "-m", "vldmcp.daemon"] if module else [str(Path(sys.executable).parent / "vldmcpd")]
    with (xdg_dirs / "daemon.log").open("w+") as log:
        process = subprocess.Popen(command, stdout=log, stderr=log, env=os.environ.copy())
        try:
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline:
                if process.poll() is not None:
                    log.seek(0)
                    pytest.fail(f"Daemon exited during startup: {log.read()}")
                pid_files = list(xdg_dirs.rglob("*.pid"))
                if any(path.read_text().strip() == str(process.pid) for path in pid_files):
                    break
                time.sleep(0.05)
            else:
                pytest.fail("Daemon did not write its PID file")
        finally:
            if process.poll() is None:
                process.send_signal(signal.SIGINT)
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)

        assert process.returncode == 0
        assert not list(xdg_dirs.rglob("*.pid"))
