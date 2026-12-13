
#!/usr/bin/env python3
"""
copy_utils.py

Copy session data, source selection processing,
argument construction, copy descriptions and rsync execution.
"""

import os

from pathlib import Path
from typing import Callable, Optional

from modules.path_utils import (
    validate_source,
    validate_copy_tree,
)

from modules.process_utils import run_command


# ---------------------------------------------------------------------
# SESSION RESTORATION
# ---------------------------------------------------------------------

def restore_sources(
    data: dict,
    minimum_count: int,
    maximum_count: int,
) -> list[Path]:
    """Extract source paths from current or legacy session data."""
    if minimum_count < 1 or maximum_count < minimum_count:
        raise ValueError("Invalid source count limits.")
    values = data.get("sources")
    if values is None:
        count = int(data["source_count"])
        if not minimum_count <= count <= maximum_count:
            raise ValueError("Invalid saved source count.")
        values = [
            data[f"source_{index}"]
            for index in range(count)
        ]
    if not isinstance(values, list):
        raise ValueError("Invalid saved sources.")
    if not minimum_count <= len(values) <= maximum_count:
        raise ValueError("Invalid saved source count.")
    sources = []
    for value in values:
        if not isinstance(value, str) or not value:
            raise ValueError("Invalid saved source path.")
        sources.append(Path(value))
    return sources


def validate_copy_session(
    data: dict,
    destination: Path,
    copy_options: dict,
    minimum_count: int,
    maximum_count: int,
) -> dict:
    """Validate saved copy settings and extract source paths."""
    saved = data["saved"]
    invalid = {
        "saved": None,
        "invalid": True,
    }
    if minimum_count < 1 or maximum_count < minimum_count:
        raise ValueError("Invalid source count limits.")
    if data["invalid"]:
        return invalid
    if saved is None:
        return data
    try:
        if saved.get("destination") != str(destination):
            raise ValueError("Saved destination does not match.")
        if saved.get("copy_mode") not in copy_options:
            raise ValueError("Invalid saved copy mode.")
        sources = restore_sources(
            saved,
            minimum_count,
            maximum_count,
        )
    except (ValueError, TypeError, KeyError, OverflowError):
        return invalid
    return {
        "saved": {
            "sources": sources,
            "mode": saved["copy_mode"],
        },
        "invalid": False,
    }


def resolve_saved_session(
    previous: dict,
    saved_sources: Optional[dict],
) -> dict:
    """Combine saved session settings with source validation results."""
    if previous["invalid"] or previous["saved"] is None:
        return previous
    if not saved_sources or not saved_sources["valid"]:
        return {
            "saved": None,
            "invalid": True,
        }
    return {
        "saved": {
            "sources": saved_sources["sources"],
            "mode": previous["saved"]["mode"],
        },
        "invalid": False,
    }


# ---------------------------------------------------------------------
# COPY SETTINGS
# ---------------------------------------------------------------------

def copy_operation_message(destination: Path, saved: dict) -> str:
    """Build the saved copy session message."""
    message = (
        "A previous copy session exists.\n\n"
        f'Copy mode: {saved["mode"]}\n'
        f'Sources: {len(saved["sources"])}\n\n'
        f"Destination:\n{destination}\n\n"
        "Resume the saved sources and copy mode?"
    )
    return message


def resolve_copy_operation(previous: dict, choice: Optional[str]) -> dict:
    """Determine which copy settings are required."""
    saved = previous["saved"]
    invalid = previous["invalid"]
    if choice is None and saved is None and not invalid:
        choice = "new"
    if choice not in ("new", "resume"):
        raise ValueError("Invalid copy operation.")
    if choice == "resume" and (saved is None or invalid):
        raise ValueError("No valid copy session to resume.")
    return {
        "new": choice == "new",
        "resume": choice == "resume",
    }


def build_copy_settings(
    operation: dict,
    saved: Optional[dict],
    sources: Optional[list[Path]],
    mode: Optional[str],
) -> dict:
    """Return the selected or restored copy settings."""
    if operation["resume"] and saved is not None:
        return saved
    if not operation["new"] or not sources or not mode:
        raise ValueError("Invalid copy settings.")
    return {
        "sources": sources,
        "mode": mode,
    }


# ---------------------------------------------------------------------
# SOURCE SELECTION
# ---------------------------------------------------------------------

def source_selection_menu(
    sources: list[Path],
    prompt: str,
    options: dict[str, str],
    minimum_count: int,
    maximum_count: int,
) -> dict:
    """Build available source-selection options."""
    if minimum_count < 1 or maximum_count < minimum_count:
        raise ValueError("Invalid source count limits.")
    count = len(sources)
    available = options.copy()
    if count == 0:
        available.pop("view_sources", None)
        available.pop("remove_sources", None)
    if count < minimum_count:
        available.pop("continue", None)
    if count >= maximum_count:
        available.pop("add_files", None)
        available.pop("add_folders", None)
    if not available:
        raise ValueError("No source-selection options available.")
    return {
        "prompt": prompt.format(count=count),
        "options": available,
    }


def source_selection_action(choice: str) -> dict:
    """Return condition flags for the selected source operation."""
    actions = (
        "add_files",
        "add_folders",
        "view_sources",
        "remove_sources",
        "continue",
    )
    if choice not in actions:
        raise ValueError("Invalid source-selection operation.")
    return {
        action: action == choice
        for action in actions
    }


def add_sources(
    sources: list[Path],
    selected: list[Path],
    destination: Path,
    log_folder_name: str,
    maximum_count: int,
) -> list[Path]:
    """Validate and append selected source paths."""
    if maximum_count < 1:
        raise ValueError("Invalid maximum source count.")
    updated = sources.copy()
    for source in selected:
        valid = validate_source(
            source,
            destination,
            updated,
            log_folder_name,
        )
        if len(updated) >= maximum_count:
            raise ValueError("Maximum source count exceeded.")
        updated.append(valid)
    return updated


def source_list_message(sources: list[Path]) -> str:
    """Build the selected source list for display."""
    values = [
        f"{index}. {source}"
        for index, source in enumerate(sources, start=1)
    ]
    summary = "\n".join(values)
    message = (
        f"Selected sources: {len(sources)}\n\n"
        f"{summary}"
    )
    return message


def source_removal_options(sources: list[Path]) -> dict[str, str]:
    """Build source-removal choices using source indexes."""
    return {
        str(index): str(source)
        for index, source in enumerate(sources)
    }


def remove_source(
    sources: list[Path],
    choice: str,
) -> list[Path]:
    """Remove the selected source from the source list."""
    try:
        index = int(choice)
    except (ValueError, TypeError):
        raise ValueError("Invalid source selection.")
    if not 0 <= index < len(sources):
        raise ValueError("Invalid source index.")
    updated = sources.copy()
    updated.pop(index)
    return updated


# ---------------------------------------------------------------------
# COPY CONFIRMATION
# ---------------------------------------------------------------------

def copy_confirmation_message(
    destination: Path,
    sources: list[Path],
    mode: str,
) -> str:
    """Build the confirmation message for the selected sources."""
    values = [str(source) for source in sources]
    summary = "\n".join(values)
    message = (
        f"Copy mode: {mode}\n\n"
        f"Destination:\n{destination}\n\n"
        f"Sources:\n{summary}"
    )
    return message


# ---------------------------------------------------------------------
# COPY ARGUMENTS
# ---------------------------------------------------------------------

def build_copy_arguments(
    mode: str,
    copy_options: dict,
    default_arguments: list[str],
) -> list[str]:
    """Build rsync arguments for the selected copy mode."""
    if mode not in copy_options:
        raise ValueError("Invalid copy mode.")
    arguments = default_arguments.copy()
    mode_arguments = copy_options[mode]
    arguments.extend(mode_arguments)
    return arguments


# ---------------------------------------------------------------------
# COPY SESSION DATA
# ---------------------------------------------------------------------

def copy_session_data(
    destination: Path,
    sources: list[Path],
    mode: str,
) -> dict:
    """Build a copy session with current and legacy source fields."""
    values = [str(source) for source in sources]
    count = len(values)
    data = {
        "destination": str(destination),
        "copy_mode": mode,
        "sources": values,
        "source_count": str(count),
    }
    for index, value in enumerate(values):
        data[f"source_{index}"] = value
    return data


# ---------------------------------------------------------------------
# COPY DESCRIPTION
# ---------------------------------------------------------------------

def describe_copy(data: dict) -> str:
    """Build the confirmed copy settings description."""
    message = (
        "FILE AND FOLDER COPY\n"
        f'Started: {data["started_at"]}\n'
        f'Destination: {data["destination"]}\n'
        f'Copy mode: {data["copy_mode"]}\n'
        "Press Control+C to stop the copy."
    )
    return message


# ---------------------------------------------------------------------
# COPY EXECUTION
# ---------------------------------------------------------------------

def run_copy(
    sources: list[Path],
    destination: Path,
    arguments: list[str],
    log: Callable[[str], None],
    log_folder_name: str,
) -> int:
    """Copy each validated source and return the first nonzero exit status."""
    for source in sources:
        log(f"Copying: {source}")
        if not destination.is_dir():
            raise OSError("Destination unavailable.")
        if not os.access(destination, os.W_OK | os.X_OK):
            raise OSError("Destination is not writable.")
        valid = validate_source(
            source,
            destination,
            [],
            log_folder_name,
        )
        target = destination / valid.name
        validate_copy_tree(valid, target)
        source_value = str(valid)
        destination_value = str(destination) + "/"
        command = ["/usr/bin/caffeinate", "-dims", "/usr/bin/rsync"]
        command.extend(arguments)
        command.extend([
            "--",
            source_value,
            destination_value,
        ])
        code = run_command(command, log)
        if code != 0:
            log(f"ERROR: rsync exited with status {code}")
            return code
        log(f"Completed source: {source}")
    return 0


# ---------------------------------------------------------------------
# COPY FINALISATION
# ---------------------------------------------------------------------

def copy_completion_details(outcome: dict) -> str:
    """Return copy-specific information for session finalisation."""
    error = outcome.get("error")
    if error:
        return f"ERROR: {error}"
    return ""
