
#!/usr/bin/env python3
"""
logging_utils.py

Session timestamps, progress logs, filtered audit logs
and session summaries.
"""

import os
import re

from datetime import datetime
from functools import partial
from pathlib import Path
from time import monotonic
from typing import Callable, Optional


# ---------------------------------------------------------------------
# TIMESTAMPS
# ---------------------------------------------------------------------

def timestamp() -> str:
    """Return the local timestamp including its UTC offset."""
    timestamp_format = "%Y-%m-%d %H:%M:%S %z"
    current = datetime.now()
    local = current.astimezone()
    formatted = local.strftime(timestamp_format)
    return formatted


# ---------------------------------------------------------------------
# LOG FILES
# ---------------------------------------------------------------------

def log_paths(
    directory: Path,
    prefix: str,
) -> tuple[Path, Path, str]:
    """Create unique progress and audit log files."""
    log_extension = ".txt"
    filename_format = "%Y-%m-%d_%H-%M-%S_%f"
    invalid_path_characters = (
        "/",
        "\n",
        "\r",
        "\0",
    )
    if not prefix:
        raise ValueError("Log prefix cannot be empty.")
    for character in invalid_path_characters:
        if character in prefix:
            raise ValueError("Invalid log prefix.")
    current = datetime.now()
    stamp = current.strftime(filename_format)
    process_id = os.getpid()
    suffix = f"{stamp}_{process_id}"
    progress = directory / f"{prefix}Progress_{suffix}{log_extension}"
    audit = directory / f"{prefix}Audit_{suffix}{log_extension}"
    progress.touch(exist_ok=False)
    try:
        audit.touch(exist_ok=False)
    except OSError:
        progress.unlink(missing_ok=True)
        raise
    return progress, audit, suffix


# ---------------------------------------------------------------------
# LOG WRITING
# ---------------------------------------------------------------------

def write_log(
    message: str,
    progress: Path,
    audit: Path,
    pattern: Optional[str] = None,
) -> None:
    """Write live progress and optionally filtered audit output."""
    log_encoding = "utf-8"
    print(message, flush=True)
    with progress.open("a", encoding=log_encoding) as stream:
        stream.write(message + "\n")
    if pattern is None:
        matched = True
    else:
        matched = re.search(pattern, message, re.IGNORECASE)
    if matched:
        with audit.open("a", encoding=log_encoding) as stream:
            stream.write(message + "\n")


def prepare_logs(
    directory: Path,
    prefix: str,
    pattern: str,
) -> dict:
    """Create log files and return streaming log callbacks."""
    re.compile(pattern, re.IGNORECASE)
    progress, audit, suffix = log_paths(directory, prefix)
    log = partial(
        write_log,
        progress=progress,
        audit=audit,
        pattern=pattern,
    )
    final_log = partial(
        write_log,
        progress=progress,
        audit=audit,
    )
    return {
        "progress": progress,
        "audit": audit,
        "suffix": suffix,
        "log": log,
        "final_log": final_log,
    }


# ---------------------------------------------------------------------
# SESSION SUMMARY
# ---------------------------------------------------------------------

def write_session_summary(
    session: Path,
    data: dict,
    status: str,
    code: int,
    started: float,
    log: Callable[[str], None],
    progress: Path,
    audit: Path,
    extra: str = "",
) -> int:
    """Write the final session summary."""
    seconds_per_hour = 3600
    seconds_per_minute = 60
    current = monotonic()
    elapsed = int(current - started)
    hours, remainder = divmod(elapsed, seconds_per_hour)
    minutes, seconds = divmod(remainder, seconds_per_minute)
    message = (
        "\nSESSION SUMMARY\n"
        f'Started: {data["started_at"]}\n'
        f'Finished: {data["last_run"]}\n'
        f"Duration: {hours:02}:{minutes:02}:{seconds:02}\n"
        f"Status: {status}\n"
        f"Exit status: {code}\n"
        f"Session file: {session}\n"
        f"Audit log: {audit}\n"
        f"Progress log: {progress}\n"
        f"{extra}"
    )
    log(message)
    return 0
