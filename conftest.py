"""Buzz the watch when a pytest run has failures. Keep say.py in this folder."""
import subprocess
import sys
from pathlib import Path

SAY = Path(__file__).with_name("say.py")
failed = []


def pytest_runtest_logreport(report):
    if report.failed and report.nodeid not in failed:
        failed.append(report.nodeid)


def pytest_terminal_summary(terminalreporter):
    if not failed:
        return

    if len(failed) == 1:
        name = failed[0].split("::")[-1].removeprefix("test_").replace("_", " ")
        message = f"{name[:20]} failed"
    else:
        message = f"{len(failed)} tests failed"
    message = message.encode("ascii", "replace").decode()

    write = terminalreporter.write_line
    write(f"Sending to watch: {message}")
    try:
        result = subprocess.run(
            [sys.executable, str(SAY), message],
            capture_output=True, text=True, timeout=45,
        )
    except subprocess.TimeoutExpired:
        write("Watch timed out.")
        return

    output = result.stdout + result.stderr
    if "<- 05 03" in output and "No reply" not in output:
        write("Watch notified.")
    else:
        write("Could not notify the watch:\n" + output.strip())
