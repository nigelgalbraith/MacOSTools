
#!/usr/bin/env python3
"""
ApplePhotosExportConstants.py

Configuration validation, actions and pipeline definitions
for the Apple Photos Export utility.
"""

from time import monotonic
from typing import Any, Dict

from modules.display_utils import display_config_doc

from modules.path_utils import (
    validate_destination,
    validate_log_directory,
)

from modules.session_utils import (
    session_path,
    load_session,
    start_session,
    finish_session,
)

from modules.logging_utils import (
    prepare_logs,
    timestamp,
    write_log,
    write_session_summary,
)

from modules.process_utils import (
    acquire_lock,
    release_lock,
)

from modules.dialog_utils import (
    select_single_destination,
    select_options,
    show_dialog,
)

from modules.photos_utils import (
    validate_session,
    export_operation_message,
    resolve_export_operation,
    additional_settings_options,
    build_export_settings,
    export_confirmation_message,
    build_export_arguments,
    dependency_paths,
    ensure_osxphotos,
    verify_osxphotos,
    export_report,
    export_session_data,
    describe_export,
    run_export,
    export_status,
    export_completion_details,
)


# ---------------------------------------------------------------------
# CONFIG PATHS
# ---------------------------------------------------------------------

CONFIG_PATH = "config/ApplePhotosExportConfig.json"
TOOL_TYPE   = "Apple Photos Export"
CONFIG_DOC  = "doc/ApplePhotosExportDoc.json"


# ---------------------------------------------------------------------
# VALIDATION CONFIG
# ---------------------------------------------------------------------

VALIDATION_CONFIG = {
    "required_job_fields": {
        "python_version": str,
        "bin_directory": str,
        "log_folder_name": str,
        "session_file_name": str,
        "lock_file_name": str,
        "log_prefix": str,
        "report_prefix": str,
        "destination_prompt": str,
        "download_missing": bool,
        "incremental_export": bool,
        "cloud_arguments": list,
        "update_arguments": list,
        "export_arguments": list,
        "organisation_options": dict,
        "version_options": dict,
        "media_options": dict,
        "settings_options": list,
        "dialogs": dict,
        "audit_pattern": str,
        "summary_pattern": str,
        "error_pattern": str,
        "success_pattern": str,
    },
}


# ---------------------------------------------------------------------
# SECONDARY VALIDATION
# ---------------------------------------------------------------------

SECONDARY_VALIDATION = {
    "dialogs": {
        "required_job_fields": {
            "export_operation": dict,
            "invalid_session": dict,
            "organisation_selection": dict,
            "version_selection": dict,
            "media_selection": dict,
            "settings_selection": dict,
            "export_confirmation": dict,
        },
    },
}


# ---------------------------------------------------------------------
# USER REQUIREMENTS
# ---------------------------------------------------------------------

REQUIRED_USER = "standard"


# ---------------------------------------------------------------------
# PLAN CONFIG
# ---------------------------------------------------------------------

PLAN_COLUMN_ORDER = [
    "paths",
    "settings",
    "arguments",
]

OPTIONAL_PLAN_COLUMNS = {}


# ---------------------------------------------------------------------
# DEPENDENCIES
# ---------------------------------------------------------------------

DEPENDENCIES = [
    "/usr/bin/caffeinate",
    "/usr/bin/osascript",
]


# ---------------------------------------------------------------------
# APPLICATION CONSTANTS
# ---------------------------------------------------------------------

APPLICATION_NAME = "ApplePhotosExport"
COMPLETION_LABEL = "APPLE_PHOTOS_EXPORT_COMPLETE"


# ---------------------------------------------------------------------
# ACTIONS
# ---------------------------------------------------------------------

ACTIONS: Dict[str, Dict[str, Any]] = {
    "_meta": {
        "title": "Apple Photos Export",
    },

    "Export Photos": {
        "verb": "export_photos",
        "prompt": "Export Apple Photos? [y/n]: ",
        "execute_state": "EXPORT",
        "post_state": "MENU_SELECTION",
        "skip_group_select": True,
        "skip_prepare_plan": False,
        "skip_confirm": True,
    },

    "Show config help": {
        "verb": "help",
        "prompt": "Show config help now? [y/n]: ",
        "execute_state": "SHOW_CONFIG_DOC",
        "post_state": "MENU_SELECTION",
        "skip_group_select": True,
        "skip_prepare_plan": True,
        "skip_confirm": True,
        "preview_safe": True,
    },

    "Cancel": {
        "verb": "cancel",
        "prompt": "",
        "execute_state": "FINALIZE",
        "post_state": "FINALIZE",
        "skip_prepare_plan": True,
    },
}


# ---------------------------------------------------------------------
# PIPELINE - SELECT DESTINATION
# ---------------------------------------------------------------------

SELECT_DESTINATION_PRE = [
    {
        "phase": "pre",
        "fn": acquire_lock,
        "args": [
            APPLICATION_NAME,
            "meta.lock_file_name",
        ],
        "result": "lock",
    },
    {
        "phase": "pre",
        "fn": select_single_destination,
        "args": [
            "meta.destination_prompt",
        ],
        "result": "selected",
    },
    {
        "phase": "pre",
        "fn": validate_destination,
        "args": [
            "ctx.selected",
            "meta.log_folder_name",
        ],
        "result": "paths",
    },
    {
        "phase": "pre",
        "fn": session_path,
        "args": [
            "ctx.paths.logs",
            "meta.session_file_name",
        ],
        "result": "session",
    },
    {
        "phase": "pre",
        "fn": validate_log_directory,
        "args": [
            "ctx.paths.logs",
            "ctx.session",
        ],
        "result": "logs_valid",
    },
]


# ---------------------------------------------------------------------
# PIPELINE - LOAD PREVIOUS SESSION
# ---------------------------------------------------------------------

LOAD_SESSION_PRE = [
    {
        "phase": "pre",
        "fn": load_session,
        "args": [
            "ctx.session",
        ],
        "result": "saved_session",
    },
    {
        "phase": "pre",
        "fn": validate_session,
        "args": [
            "ctx.saved_session",
            "meta.organisation_options",
            "meta.version_options",
            "meta.media_options",
        ],
        "result": "previous",
    },
    {
        "phase": "pre",
        "fn": export_operation_message,
        "args": [
            "ctx.paths.destination",
            "ctx.previous.saved",
        ],
        "when": "ctx.previous.saved",
        "result": "operation_message",
    },
    {
        "phase": "pre",
        "fn": show_dialog,
        "args": [
            APPLICATION_NAME,
            "meta.dialogs.invalid_session.message",
            "meta.dialogs.invalid_session.default",
            "meta.dialogs.invalid_session.options",
        ],
        "when": "ctx.previous.invalid",
        "result": "operation_choice",
    },
    {
        "phase": "pre",
        "fn": show_dialog,
        "args": [
            APPLICATION_NAME,
            "ctx.operation_message",
            "meta.dialogs.export_operation.default",
            "meta.dialogs.export_operation.options",
        ],
        "when": "ctx.previous.saved",
        "result": "operation_choice",
    },
    {
        "phase": "pre",
        "fn": resolve_export_operation,
        "args": [
            "ctx.previous",
            "ctx.operation_choice",
        ],
        "result": "operation",
    },
]


# ---------------------------------------------------------------------
# PIPELINE - SELECT SETTINGS
# ---------------------------------------------------------------------

SELECT_SETTINGS_PRE = [
    {
        "phase": "pre",
        "fn": list,
        "args": [
            "meta.organisation_options",
        ],
        "when": "ctx.operation.new",
        "result": "organisation_choices",
    },
    {
        "phase": "pre",
        "fn": select_options,
        "args": [
            APPLICATION_NAME,
            "meta.dialogs.organisation_selection.prompt",
            "meta.dialogs.organisation_selection.mode",
            "meta.dialogs.organisation_selection.default_count",
            "ctx.organisation_choices",
        ],
        "when": "ctx.operation.new",
        "result": "organisation",
    },
    {
        "phase": "pre",
        "fn": list,
        "args": [
            "meta.version_options",
        ],
        "when": "ctx.operation.new",
        "result": "version_choices",
    },
    {
        "phase": "pre",
        "fn": select_options,
        "args": [
            APPLICATION_NAME,
            "meta.dialogs.version_selection.prompt",
            "meta.dialogs.version_selection.mode",
            "meta.dialogs.version_selection.default_count",
            "ctx.version_choices",
        ],
        "when": "ctx.operation.new",
        "result": "versions",
    },
    {
        "phase": "pre",
        "fn": list,
        "args": [
            "meta.media_options",
        ],
        "when": "ctx.operation.new",
        "result": "media_choices",
    },
    {
        "phase": "pre",
        "fn": select_options,
        "args": [
            APPLICATION_NAME,
            "meta.dialogs.media_selection.prompt",
            "meta.dialogs.media_selection.mode",
            "meta.dialogs.media_selection.default_count",
            "ctx.media_choices",
        ],
        "when": "ctx.operation.new",
        "result": "media",
    },
    {
        "phase": "pre",
        "fn": additional_settings_options,
        "args": [
            "meta.settings_options",
            "meta.download_missing",
            "meta.incremental_export",
        ],
        "when": "ctx.operation.new",
        "result": "additional_options",
    },
    {
        "phase": "pre",
        "fn": select_options,
        "args": [
            APPLICATION_NAME,
            "meta.dialogs.settings_selection.prompt",
            "meta.dialogs.settings_selection.mode",
            "ctx.additional_options.default_count",
            "ctx.additional_options.options",
        ],
        "when": "ctx.operation.new",
        "result": "selected_settings",
    },
    {
        "phase": "pre",
        "fn": build_export_settings,
        "args": [
            "ctx.operation",
            "ctx.previous.saved",
            "ctx.organisation",
            "ctx.versions",
            "ctx.media",
            "ctx.selected_settings",
            "meta.settings_options",
        ],
        "result": "settings",
    },
    {
        "phase": "pre",
        "fn": build_export_arguments,
        "args": [
            "ctx.settings",
            "meta.organisation_options",
            "meta.version_options",
            "meta.media_options",
            "meta.cloud_arguments",
            "meta.update_arguments",
        ],
        "result": "arguments",
    },
    {
        "phase": "pre",
        "fn": export_confirmation_message,
        "args": [
            "ctx.paths.destination",
            "ctx.settings",
            "ctx.previous.saved",
        ],
        "result": "confirmation_message",
    },
    {
        "phase": "pre",
        "fn": show_dialog,
        "args": [
            APPLICATION_NAME,
            "ctx.confirmation_message",
            "meta.dialogs.export_confirmation.default",
            "meta.dialogs.export_confirmation.options",
        ],
        "result": "confirmation",
    },
]


# ---------------------------------------------------------------------
# PIPELINE - PREPARE EXPORT
# ---------------------------------------------------------------------

PREPARE_EXPORT_PRE = [
    {
        "phase": "pre",
        "fn": prepare_logs,
        "args": [
            "ctx.paths.logs",
            "meta.log_prefix",
            "meta.audit_pattern",
        ],
        "result": "logs",
    },
    {
        "phase": "pre",
        "fn": export_report,
        "args": [
            "ctx.paths.logs",
            "ctx.logs.suffix",
            "meta.report_prefix",
        ],
        "result": "report",
    },
    {
        "phase": "pre",
        "fn": dependency_paths,
        "args": [
            "meta.bin_directory",
        ],
        "result": "tools",
    },
    {
        "phase": "pre",
        "fn": export_session_data,
        "args": [
            "ctx.settings",
            "ctx.paths.destination",
        ],
        "result": "session_data",
    },
]


# ---------------------------------------------------------------------
# PIPELINE - EXECUTE EXPORT
# ---------------------------------------------------------------------

EXPORT_EXEC = [
    {
        "phase": "exec",
        "fn": timestamp,
        "args": [],
        "result": "now",
    },
    {
        "phase": "exec",
        "fn": monotonic,
        "args": [],
        "result": "started",
    },
    {
        "phase": "exec",
        "fn": start_session,
        "args": [
            "ctx.session",
            "ctx.session_data",
            "ctx.now",
        ],
        "result": "running_session",
    },
    {
        "phase": "exec",
        "fn": describe_export,
        "args": [
            "ctx.running_session",
            "ctx.paths.destination",
            "ctx.report",
        ],
        "result": "description",
    },
    {
        "phase": "exec",
        "fn": write_log,
        "args": [
            "ctx.description",
            "ctx.logs.progress",
            "ctx.logs.audit",
        ],
        "result": "description_logged",
    },
    {
        "phase": "exec",
        "fn": ensure_osxphotos,
        "args": [
            "ctx.tools.binary",
            "ctx.tools.osxphotos",
            "ctx.tools.uv",
            "meta.python_version",
            "ctx.logs.log",
        ],
        "result": "dependency_code",
        "exit_code": True,
    },
    {
        "phase": "exec",
        "fn": verify_osxphotos,
        "args": [
            "ctx.tools.osxphotos",
            "ctx.logs.log",
        ],
        "result": "verification_code",
        "exit_code": True,
    },
    {
        "phase": "exec",
        "fn": run_export,
        "args": [
            "ctx.paths.destination",
            "ctx.arguments",
            "ctx.report",
            "ctx.logs.log",
            "ctx.tools.osxphotos",
            "meta.export_arguments",
        ],
        "result": "export_code",
        "exit_code": True,
    },
    {
        "phase": "exec",
        "fn": export_status,
        "args": [
            "ctx.logs.progress",
            "ctx.report",
            "meta.summary_pattern",
            "meta.error_pattern",
            "meta.success_pattern",
        ],
        "result": "export_result",
    },
]


# ---------------------------------------------------------------------
# PIPELINE - CLEANUP
# ---------------------------------------------------------------------

EXPORT_CLEANUP = [
    {
        "phase": "cleanup",
        "fn": timestamp,
        "args": [],
        "when": "running_session",
        "result": "finished_at",
    },
    {
        "phase": "cleanup",
        "fn": export_completion_details,
        "args": [
            "ctx.outcome",
            "ctx.report",
            "ctx.completion_summary",
        ],
        "when": "running_session",
        "result": "completion_details",
    },
    {
        "phase": "cleanup",
        "fn": finish_session,
        "args": [
            "ctx.session",
            "ctx.running_session",
            "ctx.outcome.status",
            "ctx.finished_at",
        ],
        "when": "running_session",
        "result": "finished_session",
    },
    {
        "phase": "cleanup",
        "fn": write_session_summary,
        "args": [
            "ctx.session",
            "ctx.running_session",
            "ctx.outcome.status",
            "ctx.outcome.code",
            "ctx.started",
            "ctx.logs.final_log",
            "ctx.logs.progress",
            "ctx.logs.audit",
            "ctx.completion_details",
        ],
        "when": "running_session",
        "result": "final_code",
        "exit_code": True,
    },
    {
        "phase": "cleanup",
        "fn": release_lock,
        "args": [
            "ctx.lock",
        ],
        "when": "lock",
        "result": "lock_released",
    },
]


# ---------------------------------------------------------------------
# PIPELINE - CONFIGURATION HELP
# ---------------------------------------------------------------------

SHOW_CONFIG_DOC_EXEC = [
    {
        "phase": "exec",
        "fn": display_config_doc,
        "args": [
            CONFIG_DOC,
        ],
        "result": "display_config_doc_result",
    },
]


# ---------------------------------------------------------------------
# PIPELINE STATES
# ---------------------------------------------------------------------

PIPELINE_STATES: Dict[str, Dict[str, Any]] = {
    "EXPORT": {
        "pipeline": [
            *SELECT_DESTINATION_PRE,
            *LOAD_SESSION_PRE,
            *SELECT_SETTINGS_PRE,
            *PREPARE_EXPORT_PRE,
            *EXPORT_EXEC,
            *EXPORT_CLEANUP,
        ],
        "label": COMPLETION_LABEL,
        "completion_key": "export_result",
    },

    "SHOW_CONFIG_DOC": {
        "pipeline": [
            *SHOW_CONFIG_DOC_EXEC,
        ],
        "label": "DONE",
    },
}
