
#!/usr/bin/env python3
"""
FileFolderCopyConstants.py

Configuration validation, actions and pipeline definitions
for the File and Folder Copy utility.
"""

from time import monotonic
from typing import Any, Dict

from modules.display_utils import display_config_doc

from modules.state_machine_utils import repeat_pipeline_steps

from modules.path_utils import (
    validate_destination,
    validate_saved_sources,
    validate_log_directory,
    check_sources,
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
    Cancelled,
    select_single_destination,
    select_options,
    select_paths,
    show_dialog,
)

from modules.copy_utils import (
    validate_copy_session,
    resolve_saved_session,
    copy_operation_message,
    resolve_copy_operation,
    source_selection_menu,
    source_selection_action,
    add_sources,
    source_list_message,
    source_removal_options,
    remove_source,
    build_copy_settings,
    build_copy_arguments,
    copy_confirmation_message,
    copy_session_data,
    describe_copy,
    run_copy,
    copy_completion_details,
)


# ---------------------------------------------------------------------
# CONFIG PATHS
# ---------------------------------------------------------------------

CONFIG_PATH = "config/FileFolderCopyConfig.json"
TOOL_TYPE   = "File and Folder Copy"
CONFIG_DOC  = "doc/FileFolderCopyDoc.json"


# ---------------------------------------------------------------------
# VALIDATION CONFIG
# ---------------------------------------------------------------------

VALIDATION_CONFIG = {
    "required_job_fields": {
        "log_folder_name": str,
        "session_file_name": str,
        "lock_file_name": str,
        "log_prefix": str,
        "destination_prompt": str,
        "minimum_source_count": int,
        "maximum_source_count": int,
        "default_copy_arguments": list,
        "copy_options": dict,
        "dialogs": dict,
        "audit_pattern": str,
    },
}


# ---------------------------------------------------------------------
# SECONDARY VALIDATION
# ---------------------------------------------------------------------

SECONDARY_VALIDATION = {
    "dialogs": {
        "required_job_fields": {
            "copy_operation": dict,
            "invalid_session": dict,
            "source_selection": dict,
            "file_selection": dict,
            "folder_selection": dict,
            "source_removal": dict,
            "copy_mode": dict,
            "copy_confirmation": dict,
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
    "/usr/bin/rsync",
    "/usr/bin/caffeinate",
    "/usr/bin/osascript",
]


# ---------------------------------------------------------------------
# APPLICATION CONSTANTS
# ---------------------------------------------------------------------

APPLICATION_NAME = "FileFolderCopy"
COMPLETION_LABEL = "FILE_FOLDER_COPY_COMPLETE"


# ---------------------------------------------------------------------
# ACTIONS
# ---------------------------------------------------------------------

ACTIONS: Dict[str, Dict[str, Any]] = {
    "_meta": {
        "title": "File and Folder Copy",
    },

    "Copy Files and Folders": {
        "verb": "copy_files_and_folders",
        "prompt": "Copy selected files and folders? [y/n]: ",
        "execute_state": "COPY",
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
        "fn": validate_copy_session,
        "args": [
            "ctx.saved_session",
            "ctx.paths.destination",
            "meta.copy_options",
            "meta.minimum_source_count",
            "meta.maximum_source_count",
        ],
        "result": "previous",
    },
    {
        "phase": "pre",
        "fn": validate_saved_sources,
        "args": [
            "ctx.previous.saved.sources",
            "ctx.paths.destination",
            "meta.log_folder_name",
        ],
        "when": "ctx.previous.saved",
        "result": "saved_sources",
    },
    {
        "phase": "pre",
        "fn": resolve_saved_session,
        "args": [
            "ctx.previous",
            "ctx.saved_sources",
        ],
        "result": "previous",
    },
    {
        "phase": "pre",
        "fn": copy_operation_message,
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
            "meta.dialogs.copy_operation.default",
            "meta.dialogs.copy_operation.options",
        ],
        "when": "ctx.previous.saved",
        "result": "operation_choice",
    },
    {
        "phase": "pre",
        "fn": resolve_copy_operation,
        "args": [
            "ctx.previous",
            "ctx.operation_choice",
        ],
        "result": "operation",
    },
]


# ---------------------------------------------------------------------
# PIPELINE - SOURCE SELECTION LOOP
# ---------------------------------------------------------------------

SOURCE_SELECTION_PRE = [
    {
        "phase": "pre",
        "fn": source_selection_menu,
        "args": [
            "ctx.sources",
            "meta.dialogs.source_selection.prompt",
            "meta.dialogs.source_selection.options",
            "meta.minimum_source_count",
            "meta.maximum_source_count",
        ],
        "result": "source_menu",
    },
    {
        "phase": "pre",
        "fn": select_options,
        "args": [
            APPLICATION_NAME,
            "ctx.source_menu.prompt",
            "meta.dialogs.source_selection.mode",
            "meta.dialogs.source_selection.default_count",
            "ctx.source_menu.options",
        ],
        "result": "source_choice",
    },
    {
        "phase": "pre",
        "fn": source_selection_action,
        "args": [
            "ctx.source_choice",
        ],
        "result": "source_action",
    },
    {
        "phase": "pre",
        "fn": select_paths,
        "args": [
            "files",
            "meta.dialogs.file_selection.prompt",
        ],
        "when": "ctx.source_action.add_files",
        "result": "selected_files",
    },
    {
        "phase": "pre",
        "fn": add_sources,
        "args": [
            "ctx.sources",
            "ctx.selected_files",
            "ctx.paths.destination",
            "meta.log_folder_name",
            "meta.maximum_source_count",
        ],
        "when": "ctx.source_action.add_files",
        "result": "sources",
    },
    {
        "phase": "pre",
        "fn": select_paths,
        "args": [
            "folders",
            "meta.dialogs.folder_selection.prompt",
        ],
        "when": "ctx.source_action.add_folders",
        "result": "selected_folders",
    },
    {
        "phase": "pre",
        "fn": add_sources,
        "args": [
            "ctx.sources",
            "ctx.selected_folders",
            "ctx.paths.destination",
            "meta.log_folder_name",
            "meta.maximum_source_count",
        ],
        "when": "ctx.source_action.add_folders",
        "result": "sources",
    },
    {
        "phase": "pre",
        "fn": source_list_message,
        "args": [
            "ctx.sources",
        ],
        "when": "ctx.source_action.view_sources",
        "result": "source_message",
    },
    {
        "phase": "pre",
        "fn": show_dialog,
        "args": [
            APPLICATION_NAME,
            "ctx.source_message",
            "OK",
            ["OK"],
        ],
        "when": "ctx.source_action.view_sources",
        "result": "sources_viewed",
    },
    {
        "phase": "pre",
        "fn": source_removal_options,
        "args": [
            "ctx.sources",
        ],
        "when": "ctx.source_action.remove_sources",
        "result": "removal_options",
    },
    {
        "phase": "pre",
        "fn": select_options,
        "args": [
            APPLICATION_NAME,
            "meta.dialogs.source_removal.prompt",
            "meta.dialogs.source_removal.mode",
            "meta.dialogs.source_removal.default_count",
            "ctx.removal_options",
        ],
        "when": "ctx.source_action.remove_sources",
        "result": "removal_choice",
    },
    {
        "phase": "pre",
        "fn": remove_source,
        "args": [
            "ctx.sources",
            "ctx.removal_choice",
        ],
        "when": "ctx.source_action.remove_sources",
        "result": "sources",
    },
]


# ---------------------------------------------------------------------
# PIPELINE - SELECT SOURCES
# ---------------------------------------------------------------------

SELECT_SOURCES_PRE = [
    {
        "phase": "pre",
        "fn": list,
        "args": [],
        "when": "ctx.operation.new",
        "result": "sources",
    },
    {
        "phase": "pre",
        "fn": repeat_pipeline_steps,
        "args": [
            "job",
            "meta",
            "ctx",
            SOURCE_SELECTION_PRE,
            ["ctx.source_action.continue"],
            "SELECT_SOURCES",
            (Cancelled,),
        ],
        "when": "ctx.operation.new",
        "result": "selection_complete",
    },
    {
        "phase": "pre",
        "fn": list,
        "args": [
            "meta.copy_options",
        ],
        "when": "ctx.operation.new",
        "result": "copy_modes",
    },
    {
        "phase": "pre",
        "fn": select_options,
        "args": [
            APPLICATION_NAME,
            "meta.dialogs.copy_mode.prompt",
            "meta.dialogs.copy_mode.mode",
            "meta.dialogs.copy_mode.default_count",
            "ctx.copy_modes",
        ],
        "when": "ctx.operation.new",
        "result": "copy_mode",
    },
    {
        "phase": "pre",
        "fn": build_copy_settings,
        "args": [
            "ctx.operation",
            "ctx.previous.saved",
            "ctx.sources",
            "ctx.copy_mode",
        ],
        "result": "settings",
    },
    {
        "phase": "pre",
        "fn": check_sources,
        "args": [
            "ctx.settings.sources",
            "ctx.paths.destination",
            "meta.log_folder_name",
        ],
        "result": "sources_valid",
    },
    {
        "phase": "pre",
        "fn": build_copy_arguments,
        "args": [
            "ctx.settings.mode",
            "meta.copy_options",
            "meta.default_copy_arguments",
        ],
        "result": "arguments",
    },
    {
        "phase": "pre",
        "fn": copy_confirmation_message,
        "args": [
            "ctx.paths.destination",
            "ctx.sources_valid",
            "ctx.settings.mode",
        ],
        "result": "confirmation_message",
    },
    {
        "phase": "pre",
        "fn": show_dialog,
        "args": [
            APPLICATION_NAME,
            "ctx.confirmation_message",
            "meta.dialogs.copy_confirmation.default",
            "meta.dialogs.copy_confirmation.options",
        ],
        "result": "confirmation",
    },
]


# ---------------------------------------------------------------------
# PIPELINE - PREPARE COPY
# ---------------------------------------------------------------------

PREPARE_COPY_PRE = [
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
        "fn": copy_session_data,
        "args": [
            "ctx.paths.destination",
            "ctx.sources_valid",
            "ctx.settings.mode",
        ],
        "result": "session_data",
    },
]


# ---------------------------------------------------------------------
# PIPELINE - EXECUTE COPY
# ---------------------------------------------------------------------

COPY_EXEC = [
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
        "fn": describe_copy,
        "args": [
            "ctx.running_session",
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
        "fn": run_copy,
        "args": [
            "ctx.sources_valid",
            "ctx.paths.destination",
            "ctx.arguments",
            "ctx.logs.log",
            "meta.log_folder_name",
        ],
        "result": "copy_code",
        "exit_code": True,
    },
]


# ---------------------------------------------------------------------
# PIPELINE - CLEANUP
# ---------------------------------------------------------------------

COPY_CLEANUP = [
    {
        "phase": "cleanup",
        "fn": timestamp,
        "args": [],
        "when": "running_session",
        "result": "finished_at",
    },
    {
        "phase": "cleanup",
        "fn": copy_completion_details,
        "args": [
            "ctx.outcome",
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
    "COPY": {
        "pipeline": [
            *SELECT_DESTINATION_PRE,
            *LOAD_SESSION_PRE,
            *SELECT_SOURCES_PRE,
            *PREPARE_COPY_PRE,
            *COPY_EXEC,
            *COPY_CLEANUP,
        ],
        "label": COMPLETION_LABEL,
    },

    "SHOW_CONFIG_DOC": {
        "pipeline": [
            *SHOW_CONFIG_DOC_EXEC,
        ],
        "label": "DONE",
    },
}
