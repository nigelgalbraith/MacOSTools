
#!/usr/bin/env python3
"""
process_utils.py

Process locking, signal handling and live command execution.
"""

import fcntl
import os
import signal
import subprocess

from pathlib import Path
from typing import Callable, Optional


# ---------------------------------------------------------------------
# PROCESS LOCKING
# ---------------------------------------------------------------------

def acquire_lock(application: str, filename: str) -> int:
    """Acquire a nonblocking exclusive application lock."""
    application_support_directory = "Library/Application Support"
    lock_file_mode = 0o600
    lock_flags = (
        os.O_CREAT |
        os.O_RDWR |
        os.O_NOFOLLOW
    )
    lock_mode = (
        fcntl.LOCK_EX |
        fcntl.LOCK_NB
    )
    home = Path.home()
    directory = home / application_support_directory / application
    directory.mkdir(parents=True, exist_ok=True)
    lock_path = directory / filename
    descriptor = os.open(lock_path, lock_flags, lock_file_mode)
    try:
        fcntl.flock(descriptor, lock_mode)
    except OSError as error:
        os.close(descriptor)
        raise RuntimeError(
            "An operation is already running or the lock is unavailable."
        ) from error
    return descriptor


def release_lock(descriptor: int) -> None:
    """Release an acquired process lock."""
    os.close(descriptor)


# ---------------------------------------------------------------------
# COMMAND EXECUTION
# ---------------------------------------------------------------------

def run_command(
    arguments: list[str],
    log: Callable[[str], None],
    environment: Optional[dict[str, str]] = None,
) -> int:
    """Stream command output and return the process exit status."""
    process_timeout = 10
    process = subprocess.Popen(
        arguments,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
        env=environment,
        start_new_session=True,
    )
    try:
        for line in process.stdout:
            message = line.rstrip("\n")
            log(message)
        code = process.wait()
        return code
    except BaseException:
        status = process.poll()
        if status is None:
            try:
                os.killpg(process.pid, signal.SIGINT)
            except ProcessLookupError:
                pass
            try:
                process.wait(timeout=process_timeout)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait()
        raise
    finally:
        process.stdout.close()


# ---------------------------------------------------------------------
# SIGNAL HANDLING
# ---------------------------------------------------------------------

def interrupt(signum: int, frame) -> None:
    """Convert a termination signal into a keyboard interruption."""
    error = KeyboardInterrupt()
    error.exit_code = 128 + signum
    raise error


def configure_signals() -> None:
    """Install interruption handlers for termination and hangup."""
    termination_signals = (
        signal.SIGTERM,
        signal.SIGHUP,
    )
    for termination_signal in termination_signals:
        signal.signal(termination_signal, interrupt)
