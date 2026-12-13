
#!/usr/bin/env python3
"""
session_utils.py

Atomic JSON session storage, session initialisation and finalisation.
"""

import json
import os
import tempfile

from pathlib import Path


# ---------------------------------------------------------------------
# SESSION PATH
# ---------------------------------------------------------------------

def session_path(logs: Path, filename: str) -> Path:
    """Resolve the session filename and reject unsafe paths."""
    invalid_filenames = ("", ".", "..")
    invalid_path_characters = ("/", "\n", "\r", "\0")
    if filename in invalid_filenames:
        raise ValueError("Invalid session filename.")
    for character in invalid_path_characters:
        if character in filename:
            raise ValueError("Invalid session filename.")
    path = logs / filename
    if path.is_symlink():
        raise ValueError("Unsafe session file.")
    return path


# ---------------------------------------------------------------------
# SESSION STORAGE
# ---------------------------------------------------------------------

def read_session(path: Path) -> dict:
    """Read a JSON session object."""
    with path.open(encoding="utf-8") as stream:
        data = json.load(stream)
    if not isinstance(data, dict):
        raise ValueError("Invalid session object.")
    return data


def load_session(path: Path) -> dict:
    """Load an optional session and report invalid session data."""
    try:
        saved = read_session(path)
    except FileNotFoundError:
        return {
            "saved": None,
            "invalid": False,
        }
    except (OSError, ValueError):
        return {
            "saved": None,
            "invalid": True,
        }
    return {
        "saved": saved,
        "invalid": False,
    }


def write_session(path: Path, data: dict) -> None:
    """Atomically replace a JSON session file."""
    descriptor, temporary = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            json.dump(
                data,
                stream,
                ensure_ascii=False,
                indent=2,
                sort_keys=True,
            )
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


# ---------------------------------------------------------------------
# SESSION INITIALISATION
# ---------------------------------------------------------------------

def start_session(path: Path, data: dict, now: str) -> dict:
    """Persist a running session and return the stored data."""
    result = data.copy()
    result.update(
        started_at=now,
        last_run=now,
        status="RUNNING",
    )
    write_session(path, result)
    return result


# ---------------------------------------------------------------------
# SESSION FINALISATION
# ---------------------------------------------------------------------

def finish_session(path: Path, data: dict, status: str, now: str) -> dict:
    """Persist the final session status and return the stored data."""
    data.update(
        last_run=now,
        status=status,
    )
    write_session(path, data)
    return data
