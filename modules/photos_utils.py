
#!/usr/bin/env python3
"""
photos_utils.py

Apple Photos session validation, settings processing, dependency
management, argument construction and export operations.
"""

import os
import re

from pathlib import Path
from typing import Callable, Optional

from modules.process_utils import run_command


# ---------------------------------------------------------------------
# CONSTANTS
# ---------------------------------------------------------------------

REQUIRED_SESSION_FIELDS = (
    "status",
    "started_at",
    "last_run",
)


# ---------------------------------------------------------------------
# SESSION VALIDATION
# ---------------------------------------------------------------------

def validate_session(
    data: dict,
    organisation_choices: dict,
    version_choices: dict,
    media_choices: dict,
) -> dict:
    """Validate the previous export session against configured options."""
    saved = data["saved"]
    invalid = {
        "saved": None,
        "invalid": True,
    }
    if data["invalid"]:
        return invalid
    if saved is None:
        return data
    if not isinstance(saved, dict):
        return invalid
    organisation = saved.get("organisation")
    versions = saved.get("versions")
    media = saved.get("media")
    cloud = saved.get("download_missing")
    update = saved.get("incremental_export")
    if not isinstance(organisation, str):
        return invalid
    if not isinstance(versions, str):
        return invalid
    if not isinstance(media, str):
        return invalid
    if organisation not in organisation_choices:
        return invalid
    if versions not in version_choices:
        return invalid
    if media not in media_choices:
        return invalid
    if cloud not in ("Enabled", "Disabled"):
        return invalid
    if update not in ("Enabled", "Disabled"):
        return invalid
    for key in REQUIRED_SESSION_FIELDS:
        value = saved.get(key)
        if not isinstance(value, str):
            return invalid
        if not value:
            return invalid
    return {
        "saved": saved,
        "invalid": False,
    }


# ---------------------------------------------------------------------
# EXPORT OPERATION
# ---------------------------------------------------------------------

def export_operation_message(
    destination: Path,
    saved: dict,
) -> str:
    """Build the previous export session message."""
    status = saved["status"]
    if status == "RUNNING":
        status = (
            "INTERRUPTED "
            "(previous run did not record an end)"
        )
    message = (
        "Previous export detected\n\n"
        f'Last started: {saved["started_at"]}\n'
        f'Last updated: {saved["last_run"]}\n'
        f"Status: {status}\n\n"
        f'Organisation: {saved["organisation"]}\n'
        f'Versions: {saved["versions"]}\n'
        f'Media: {saved["media"]}\n'
        f'iCloud downloads: {saved["download_missing"]}\n'
        f'Incremental export: {saved["incremental_export"]}\n\n'
        f"Destination:\n{destination}"
    )
    if saved["incremental_export"] == "Disabled":
        message += (
            "\n\nResume enables incremental export "
            "to avoid re-exporting unchanged files."
        )
    return message


def resolve_export_operation(
    previous: dict,
    choice: Optional[str],
) -> dict:
    """Determine whether to configure or resume an export."""
    saved = previous["saved"]
    invalid = previous["invalid"]
    if choice is None and saved is None and not invalid:
        choice = "new"
    if choice not in ("new", "resume"):
        raise ValueError("Invalid export operation.")
    if choice == "resume" and (saved is None or invalid):
        raise ValueError("No valid export session to resume.")
    return {
        "new": choice == "new",
        "resume": choice == "resume",
    }


# ---------------------------------------------------------------------
# EXPORT SETTINGS
# ---------------------------------------------------------------------

def additional_settings_options(
    settings_options: list[str],
    download_missing: bool,
    incremental_export: bool,
) -> dict:
    """Order additional settings with enabled defaults first."""
    if len(settings_options) != 2:
        raise ValueError("Exactly two additional export settings are required.")
    if settings_options[0] == settings_options[1]:
        raise ValueError("Export settings must have distinct names.")
    default_options = []
    other_options = []
    if download_missing:
        default_options.append(settings_options[0])
    else:
        other_options.append(settings_options[0])
    if incremental_export:
        default_options.append(settings_options[1])
    else:
        other_options.append(settings_options[1])
    return {
        "options": default_options + other_options,
        "default_count": len(default_options),
    }


def build_export_settings(
    operation: dict,
    saved: Optional[dict],
    organisation: Optional[str],
    versions: Optional[str],
    media: Optional[str],
    selected_settings: Optional[list[str]],
    settings_options: list[str],
) -> dict:
    """Return the selected or restored export settings."""
    if operation["resume"] and saved is not None:
        data = saved.copy()
        data["operation"] = "Resume Export"
        data["previous_run"] = saved["started_at"]
        data["incremental_export"] = "Enabled"
        return data
    if not operation["new"] or not organisation or not versions or not media:
        raise ValueError("Invalid export settings.")
    if len(settings_options) != 2:
        raise ValueError("Exactly two additional export settings are required.")
    if settings_options[0] == settings_options[1]:
        raise ValueError("Export settings must have distinct names.")
    if selected_settings is None:
        raise ValueError("Additional export settings were not selected.")
    if any(setting not in settings_options for setting in selected_settings):
        raise ValueError("Invalid additional export setting.")
    cloud = "Disabled"
    update = "Disabled"
    if settings_options[0] in selected_settings:
        cloud = "Enabled"
    if settings_options[1] in selected_settings:
        update = "Enabled"
    return {
        "organisation": organisation,
        "versions": versions,
        "media": media,
        "download_missing": cloud,
        "incremental_export": update,
        "operation": "New Export",
        "previous_run": "None",
    }


# ---------------------------------------------------------------------
# EXPORT CONFIRMATION
# ---------------------------------------------------------------------

def export_confirmation_message(
    destination: Path,
    data: dict,
    saved: Optional[dict],
) -> str:
    """Build the selected export configuration for confirmation."""
    message = (
        f'Operation: {data["operation"]}\n'
        f'Export Organisation: {data["organisation"]}\n'
        f'Export Versions: {data["versions"]}\n'
        f'Media Type: {data["media"]}\n'
        f'iCloud Downloads: {data["download_missing"]}\n'
        f'Incremental Export: {data["incremental_export"]}\n\n'
        f"Destination:\n{destination}"
    )
    if saved is not None:
        if data["organisation"] != saved["organisation"]:
            message += (
                "\n\nWARNING: The previous export used a "
                "different folder organisation. Existing "
                "exported files will remain in the destination."
            )
    return message


# ---------------------------------------------------------------------
# EXPORT ARGUMENTS
# ---------------------------------------------------------------------

def build_export_arguments(
    data: dict,
    organisation_choices: dict,
    version_choices: dict,
    media_choices: dict,
    cloud_arguments: list[str],
    update_arguments: list[str],
) -> list[str]:
    """Build OSXPhotos arguments from the selected export settings."""
    organisation = data["organisation"]
    versions = data["versions"]
    media = data["media"]
    cloud = data["download_missing"]
    update = data["incremental_export"]
    arguments = []
    arguments.extend(organisation_choices[organisation])
    arguments.extend(version_choices[versions])
    arguments.extend(media_choices[media])
    if cloud == "Enabled":
        arguments.extend(cloud_arguments)
    if update == "Enabled":
        arguments.extend(update_arguments)
    return arguments


# ---------------------------------------------------------------------
# DEPENDENCY PATHS
# ---------------------------------------------------------------------

def dependency_paths(bin_directory: str) -> dict:
    """Resolve the current user's managed tool paths."""
    home = Path.home()
    binary = home / bin_directory
    default_uv = binary / "uv"
    uv_path = os.environ.get(
        "MACOSTOOLS_UV",
        str(default_uv),
    )
    uv = Path(uv_path)
    osxphotos = binary / "osxphotos"
    return {
        "binary": binary,
        "osxphotos": osxphotos,
        "uv": uv,
    }


# ---------------------------------------------------------------------
# DEPENDENCY INSTALLATION
# ---------------------------------------------------------------------

def ensure_osxphotos(
    binary: Path,
    osxphotos: Path,
    uv: Path,
    python_version: str,
    log: Callable[[str], None],
) -> int:
    """Install OSXPhotos if its executable is unavailable."""
    log("Checking OSXPhotos installation...")
    installed = osxphotos.is_file() and os.access(osxphotos, os.X_OK)
    if installed:
        return 0
    if not uv.is_file() or not os.access(uv, os.X_OK):
        raise RuntimeError("uv executable is unavailable.")
    log("Installing OSXPhotos...")
    environment = os.environ.copy()
    environment["UV_TOOL_BIN_DIR"] = str(binary)
    command = [
        str(uv),
        "tool",
        "install",
        "--python",
        python_version,
        "osxphotos",
    ]
    code = run_command(
        command,
        log,
        environment,
    )
    return code


def verify_osxphotos(
    osxphotos: Path,
    log: Callable[[str], None],
) -> int:
    """Verify the installed OSXPhotos executable."""
    available = osxphotos.is_file() and os.access(osxphotos, os.X_OK)
    if not available:
        raise RuntimeError("OSXPhotos executable is unavailable.")
    command = [
        str(osxphotos),
        "--version",
    ]
    code = run_command(command, log)
    return code


# ---------------------------------------------------------------------
# EXPORT REPORT
# ---------------------------------------------------------------------

def export_report(
    logs: Path,
    suffix: str,
    report_prefix: str,
) -> Path:
    """Return the CSV report path for the current export."""
    if not report_prefix:
        raise ValueError("Report prefix cannot be empty.")
    if any(character in report_prefix for character in ("/", "\n", "\r", "\0")):
        raise ValueError("Invalid report prefix.")
    filename = f"{report_prefix}_{suffix}.csv"
    report = logs / filename
    if report.exists() or report.is_symlink():
        raise ValueError("Export report path already exists.")
    return report


# ---------------------------------------------------------------------
# EXPORT SESSION DATA
# ---------------------------------------------------------------------

def export_session_data(
    data: dict,
    destination: Path,
) -> dict:
    """Prepare export settings for persistent storage."""
    result = data.copy()
    result["destination"] = str(destination) + "/"
    return result


# ---------------------------------------------------------------------
# EXPORT DESCRIPTION
# ---------------------------------------------------------------------

def describe_export(
    data: dict,
    destination: Path,
    report: Path,
) -> str:
    """Build the confirmed export configuration description."""
    message = (
        "APPLE PHOTOS EXPORT\n"
        f'Started: {data["started_at"]}\n'
        f'Operation: {data["operation"]}\n'
        f'Previous run: {data["previous_run"]}\n'
        f"Destination: {destination}\n"
        f'Organisation: {data["organisation"]}\n'
        f'Versions: {data["versions"]}\n'
        f'Media Type: {data["media"]}\n'
        f'iCloud Downloads: {data["download_missing"]}\n'
        f'Incremental Export: {data["incremental_export"]}\n'
        f"Export report: {report}"
    )
    return message


# ---------------------------------------------------------------------
# EXPORT EXECUTION
# ---------------------------------------------------------------------

def run_export(
    destination: Path,
    arguments: list[str],
    report: Path,
    log: Callable[[str], None],
    osxphotos: Path,
    export_arguments: list[str],
) -> int:
    """Execute the configured export and return its exit status."""
    log(
        "STARTING PHOTO EXPORT\n"
        "Press Control+C to stop the export."
    )
    environment = os.environ.copy()
    environment.update({
        "PYTHONUNBUFFERED": "1",
        "NO_COLOR": "1",
    })
    command = [
        "/usr/bin/caffeinate",
        "-dims",
        str(osxphotos),
        "export",
        str(destination),
    ]
    command.extend(arguments)
    command.extend(export_arguments)
    command.append(str(report))
    code = run_command(
        command,
        log,
        environment,
    )
    return code


# ---------------------------------------------------------------------
# EXPORT STATUS
# ---------------------------------------------------------------------

def export_status(
    progress: Path,
    report: Path,
    summary_pattern: str,
    error_pattern: str,
    success_pattern: str,
) -> tuple[str, str]:
    """Determine completion status from the progress log and CSV report."""
    summary = ""
    with progress.open(encoding="utf-8") as stream:
        for line in stream:
            match = re.search(summary_pattern, line)
            if match:
                summary = line.strip()
    errors = re.search(error_pattern, summary)
    if errors:
        return "COMPLETED WITH ERRORS", summary
    success = re.search(success_pattern, summary)
    report_exists = report.is_file()
    if success and report_exists:
        report_info = report.stat()
        if report_info.st_size > 0:
            return "COMPLETED", summary
    return "FINISHED - CHECK REPORT", summary


# ---------------------------------------------------------------------
# EXPORT FINALISATION
# ---------------------------------------------------------------------

def export_completion_details(
    outcome: dict,
    report: Path,
    summary: str,
) -> str:
    """Return export-specific information for session finalisation."""
    extra = f"{summary}\nCSV report: {report}"
    available = False
    try:
        if report.is_file():
            info = report.stat()
            available = info.st_size > 0
    except OSError:
        pass
    if not available:
        extra += "\nCSV report unavailable or incomplete."
    error = outcome.get("error")
    if error:
        extra += f"\nERROR: {error}"
    return extra
