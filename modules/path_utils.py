
#!/usr/bin/env python3
"""
path_utils.py

Filesystem path resolution, destination validation,
source validation and copy safety.
"""

import os
import stat
import unicodedata

from pathlib import Path


# ---------------------------------------------------------------------
# CONSTANTS
# ---------------------------------------------------------------------

INVALID_PATH_CHARACTERS = (
    "\n",
    "\r",
    "\0",
)


# ---------------------------------------------------------------------
# PATH RESOLUTION
# ---------------------------------------------------------------------

def normalise_name(name: str) -> str:
    """Normalise a filename for conservative collision detection."""
    folded = name.casefold()
    normalised = unicodedata.normalize("NFD", folded)
    return normalised


def resolve_path(value: str | Path) -> Path:
    """Resolve an existing path and reject unsupported characters."""
    path = Path(value)
    for character in INVALID_PATH_CHARACTERS:
        if character in str(path):
            raise ValueError("Path contains unsupported characters.")
    resolved = path.resolve(strict=True)
    for character in INVALID_PATH_CHARACTERS:
        if character in str(resolved):
            raise ValueError("Resolved path contains unsupported characters.")
    return resolved


def paths_overlap(first: Path, second: Path) -> bool:
    """Determine whether two paths overlap."""
    return (
        first == second
        or first in second.parents
        or second in first.parents
    )


# ---------------------------------------------------------------------
# DESTINATION VALIDATION
# ---------------------------------------------------------------------

def validate_destination(
    value: str | Path,
    log_name: str,
) -> dict[str, Path]:
    """Validate a writable destination and prepare its log folder."""
    invalid_directory_names = ("", ".", "..")
    if log_name in invalid_directory_names:
        raise ValueError("Invalid log directory name.")
    if "/" in log_name:
        raise ValueError("Log directory must be a single directory name.")
    for character in INVALID_PATH_CHARACTERS:
        if character in log_name:
            raise ValueError("Invalid log directory name.")
    destination = resolve_path(value)
    if destination == Path("/"):
        raise ValueError("The filesystem root cannot be a destination.")
    if not destination.is_dir():
        raise ValueError("Destination must be a directory.")
    if not os.access(destination, os.W_OK | os.X_OK):
        raise ValueError("Destination directory is not writable.")
    logs = destination / log_name
    if logs.is_symlink():
        raise ValueError("Unsafe log directory.")
    logs.mkdir(exist_ok=True)
    if not logs.is_dir():
        raise ValueError("Log path is not a directory.")
    if not os.access(logs, os.W_OK | os.X_OK):
        raise ValueError("Log directory is not writable.")
    return {
        "destination": destination,
        "logs": logs,
    }


# ---------------------------------------------------------------------
# SOURCE VALIDATION
# ---------------------------------------------------------------------

def validate_source(
    value: str | Path,
    destination: Path,
    sources: list[Path],
    log_name: str,
) -> Path:
    """Validate a source against the destination and existing selections."""
    path = Path(value)
    if path.is_symlink():
        raise ValueError("Symbolic link source.")
    source = resolve_path(path)
    if source == Path("/"):
        raise ValueError("The filesystem root cannot be a source.")
    if not os.access(source, os.R_OK):
        raise ValueError("Source is not readable.")
    if not source.is_file() and not source.is_dir():
        raise ValueError("Unsupported source type.")
    name = normalise_name(source.name)
    log_directory_name = normalise_name(log_name)
    overlap = paths_overlap(source, destination)
    if name == log_directory_name or overlap:
        raise ValueError("Source overlaps destination or logs.")
    target = destination / source.name
    if target.is_symlink():
        raise ValueError("Symbolic link target.")
    if target.exists():
        resolved = target.resolve(strict=True)
        overlap = paths_overlap(source, resolved)
        identical = source.samefile(target)
        conflicting_type = source.is_dir() != target.is_dir()
        if overlap or identical or conflicting_type:
            raise ValueError("Conflicting destination.")
    for other in sources:
        other_name = normalise_name(other.name)
        overlap = paths_overlap(source, other)
        identical = source.samefile(other)
        if overlap or identical or name == other_name:
            raise ValueError("Duplicate or overlapping sources.")
        other_target = destination / other.name
        if target.exists() and other_target.exists():
            identical = target.samefile(other_target)
            if identical:
                raise ValueError("Conflicting destination names.")
    return source


def validate_saved_sources(
    sources: list[Path],
    destination: Path,
    log_name: str,
) -> dict:
    """Validate saved source paths without terminating the pipeline."""
    checked = []
    try:
        for source in sources:
            valid = validate_source(
                source,
                destination,
                checked,
                log_name,
            )
            checked.append(valid)
    except (OSError, ValueError, RuntimeError) as error:
        return {
            "sources": [],
            "valid": False,
            "error": str(error),
        }
    return {
        "sources": checked,
        "valid": bool(checked),
        "error": "",
    }


# ---------------------------------------------------------------------
# COPY TREE VALIDATION
# ---------------------------------------------------------------------

def validate_copy_tree(
    source: Path,
    target: Path,
) -> None:
    """Reject unsafe source and target entries before copying."""
    supported_file_types = (
        stat.S_IFREG,
        stat.S_IFDIR,
    )
    pending = [(source, target)]
    while pending:
        current, output = pending.pop()
        info = current.lstat()
        kind = stat.S_IFMT(info.st_mode)
        if kind not in supported_file_types:
            raise ValueError(f"Unsupported source: {current}")
        try:
            existing = output.lstat()
        except FileNotFoundError:
            existing = None
        if existing is not None:
            existing_kind = stat.S_IFMT(existing.st_mode)
            if existing_kind != kind:
                raise ValueError(f"Unsafe destination: {output}")
            if kind == stat.S_IFREG and existing.st_nlink > 1:
                raise ValueError(f"Hard-linked destination: {output}")
            source_identity = (info.st_dev, info.st_ino)
            target_identity = (existing.st_dev, existing.st_ino)
            if source_identity == target_identity:
                raise ValueError(
                    f"Source and destination are identical: {current}"
                )
        if kind == stat.S_IFDIR:
            names = set()
            for child in current.iterdir():
                name = normalise_name(child.name)
                if name in names:
                    raise ValueError(f"Conflicting source names: {child}")
                names.add(name)
                child_target = output / child.name
                pending.append((child, child_target))


def check_sources(
    sources: list[Path],
    destination: Path,
    log_folder_name: str,
) -> list[Path]:
    """Validate source trees and destination conflicts."""
    if not sources:
        raise ValueError("No sources selected.")
    checked = []
    for source in sources:
        valid = validate_source(
            source,
            destination,
            checked,
            log_folder_name,
        )
        target = destination / valid.name
        validate_copy_tree(valid, target)
        checked.append(valid)
    return checked


# ---------------------------------------------------------------------
# LOG DIRECTORY VALIDATION
# ---------------------------------------------------------------------

def validate_log_directory(
    logs: Path,
    session: Path,
) -> None:
    """Reject unsafe or unavailable log paths before starting work."""
    if logs.is_symlink():
        raise ValueError("Symbolic link log directory.")
    if not logs.is_dir():
        raise ValueError("Log directory is unavailable.")
    if not os.access(logs, os.W_OK | os.X_OK):
        raise ValueError("Log directory is not writable.")
    if session.parent != logs:
        raise ValueError("Session file must be inside the log directory.")
    if session.is_symlink():
        raise ValueError("Symbolic link session file.")
    if session.exists():
        info = session.lstat()
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("Unsupported session file type.")
        if info.st_nlink > 1:
            raise ValueError("Hard-linked session file.")
        if not os.access(session, os.W_OK):
            raise ValueError("Session file is not writable.")
