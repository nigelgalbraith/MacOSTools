
# MacOSTools

A collection of macOS IT utilities. One Bash launcher manages a
user-local Python 3.13 runtime using uv. The applications and shared
modules are written in Python.

The utilities use a generic constants-driven state machine to execute
application pipelines.


## Structure

```text
MacOSTools/
├── MacOSTools.sh
├── MacOSLoader.py
├── config/
│   ├── ApplePhotosExportConfig.json
│   └── FileFolderCopyConfig.json
├── constants/
│   ├── __init__.py
│   ├── ApplePhotosExportConstants.py
│   └── FileFolderCopyConstants.py
├── doc/
│   ├── ApplePhotosExportDoc.json
│   └── FileFolderCopyDoc.json
├── modules/
│   ├── __init__.py
│   ├── system_utils.py
│   ├── json_utils.py
│   ├── package_utils.py
│   ├── display_utils.py
│   ├── state_machine_utils.py
│   ├── dialog_utils.py
│   ├── path_utils.py
│   ├── session_utils.py
│   ├── logging_utils.py
│   ├── process_utils.py
│   ├── photos_utils.py
│   └── copy_utils.py
├── tests/
├── LICENSE
└── README.md
```


## Requirements

- A compatible macOS release.
- Terminal and Bash.
- Native macOS osascript and caffeinate utilities.
- Native macOS rsync for File and Folder Copy.
- Internet access for initial dependency installation.
- Appropriate Photos, Automation and filesystem permissions.

Python 3.13 and uv are installed into the current user's account
when required.

Homebrew is supported for utilities requiring additional packages.
It is not required by the current utilities.

Both utilities require standard-user execution. Administrator
accounts may run the utilities without elevated privileges.

Do not run the utilities using sudo or as root.

Compatibility with every macOS release is not guaranteed.


## Usage

Extract the archive, open Terminal in the extracted directory and run:

```bash
/bin/bash MacOSTools.sh
```

The launcher sets the working directory to the project directory.


### Main menu

```text
1) Apple Photos Export utility
2) File and Folder Copy utility
3) Exit
```

Each utility provides its own action menu.


### Apple Photos Export menu

```text
1) Export Photos
2) Show config help
3) Cancel
```


### File and Folder Copy menu

```text
1) Copy Files and Folders
2) Show config help
3) Cancel
```

The main menu returns when a utility is closed during an
interactive session.


## Dependency management

Dependency management is separated into three areas.


### Python runtime

The Bash launcher installs uv into `~/.local/bin` if it is missing
and requests managed Python 3.13.

The launcher passes the uv executable path to the applications
using the `MACOSTOOLS_UV` environment variable.

A separately installed Python runtime is not required for
normal macOS execution.


### Application dependencies

Application dependencies are declared in each application's
constants file using `DEPENDENCIES`.

Apple Photos Export requires:

```python
DEPENDENCIES = [
    "/usr/bin/caffeinate",
    "/usr/bin/osascript",
]
```

File and Folder Copy requires:

```python
DEPENDENCIES = [
    "/usr/bin/rsync",
    "/usr/bin/caffeinate",
    "/usr/bin/osascript",
]
```

The loader uses its existing dependency-checking and installation
states for all declared dependencies.

Absolute executable paths are checked directly.

Missing native macOS executables are reported as unavailable
and are not passed to Homebrew for installation.

Homebrew package names may also be declared for future utilities.

Missing Homebrew packages are installed and subsequently verified.

Homebrew itself is not automatically installed.

When `DEPENDENCIES` is empty, dependency installation is skipped.


### Apple Photos Export dependency

Apple Photos Export installs OSXPhotos separately using uv when
required.

Its installation directory and Python version are obtained
from the application configuration.

The export pipeline verifies that OSXPhotos is executable
before starting an export.

Installed dependencies remain in their respective installation
locations after use.

Review dependencies and obtain customer approval before installing
software on customer computers.


## Configuration

Application settings are stored in JSON configuration files.

| Utility | Configuration |
|---|---|
| Apple Photos Export | config/ApplePhotosExportConfig.json |
| File and Folder Copy | config/FileFolderCopyConfig.json |

Each configuration contains one or more named groups.

The current Apple Photos Export and File and Folder Copy actions
automatically use the first configured group.

The generic loader also supports group selection for future
utilities that require it.

Configuration files are validated before application actions
are executed.

Configurable values include:

- Log directory names.
- Session filenames.
- Lock filenames.
- Log filename prefixes.
- Destination selection prompts.
- Application options.
- Dialog prompts and labels.
- Dialog selection modes and default selections.
- Command arguments.
- Logging patterns.

Application configuration values are separate from fixed
implementation constants.


### Dialog configuration

Both utilities define configurable application dialogs under
the `dialogs` configuration section.

Dialog definitions contain the prompts, options, default
selections and selection modes required by the pipeline.

Dictionary-based dialog options associate stable operation
identifiers with displayed labels.

For example:

```json
{
    "options": {
        "cancel": "Cancel",
        "new": "New Copy",
        "resume": "Resume Copy"
    },
    "default": "resume"
}
```

Displayed labels may be customised.

Operation identifiers must remain compatible with the
application pipeline and associated processing functions.

Single-selection dialogs return one selected option.

Multiple-selection dialogs return a list of selected options.

The pipeline determines when each application dialog is displayed.


### Configuration documentation

Each configuration has a corresponding documentation file.

| Utility | Documentation |
|---|---|
| Apple Photos Export | doc/ApplePhotosExportDoc.json |
| File and Folder Copy | doc/FileFolderCopyDoc.json |

Documentation files contain:

- `FIXED_FIELDS`: Required configuration field names.
- `EDITABLE_FIELDS`: Fields and groups that may be edited.
- `EXAMPLE`: Example configuration.
- `DESCRIPTION`: Configuration field descriptions.

Select `Show config help` from the relevant utility menu
to display its configuration documentation.


## Apple Photos Export

Select a destination, then choose New Export or Resume Export
if a valid saved session exists.

If a previous session contains invalid settings, the utility
offers to start a new export configuration.

For a new export, select organisation, versions, media and
additional settings, then confirm.


### Organisation

| Organisation | Example |
|---|---|
| By Album | Family/IMG_1234.JPG |
| Preserve Folder and Album Hierarchy | Family/Christmas/IMG_1234.JPG |
| By Year | 2024/IMG_1234.JPG |
| By Year and Month | 2024/06/IMG_1234.JPG |
| By Year, Month and Day | 2024/06/15/IMG_1234.JPG |
| All Photos - Single Folder | IMG_1234.JPG |
| Unassigned Photos Only | IMG_1234.JPG |


### Versions

- Originals Only.
- Edited Versions Where Available.
- Originals and Edited Versions.


### Media

- Photos and Videos.
- Photos Only.
- Videos Only.


### Additional settings

- Download Missing iCloud Originals.
- Incremental Export.

Both settings are enabled by default and can be configured
in the application JSON file.

The additional settings dialog permits multiple selections.

Resume reuses saved settings and enables incremental export.

The original Photos library is not intentionally modified.

iCloud downloads may populate local originals.

Use separate destinations for different organisation methods.

Photos in multiple albums may appear in multiple exported folders.


### Export logs and sessions

The default log directory is `ExportLogs/` inside the selected
destination.

It contains:

- `ExportSession.json`
- `ExportProgress_*.txt`
- `ExportAudit_*.txt`
- `ExportReport_*.csv`

The CSV report is generated by OSXPhotos.

Retain the session file and `.osxphotos_export.db` for resume.

Review the export summary and CSV report for missing files
or errors.

The export completion status is determined using the configured
summary, error and success patterns.

A completed command does not necessarily mean that every
photograph or video was successfully exported.


## File and Folder Copy

Select a single destination.

Choose New Copy or Resume Copy if a valid saved session exists.

If a previous session contains invalid settings or unavailable
sources, the utility offers to start a new copy configuration.

Add files and folders from multiple locations, view or remove
selections, then choose Continue.

Select a copy mode and confirm.

Selected folder names and their internal directory hierarchy
are retained.


### Source selection

- Add Files.
- Add Folders.
- View Selected Sources.
- Remove Selected Sources.
- Continue.

The minimum and maximum number of selected sources are
controlled by the application configuration.

The source-selection menu is executed as a repeated pipeline.

Available operations depend on the current number of sources
and the configured source-count limits.

View and Remove are unavailable when no sources are selected.

Continue is available when the minimum source count is satisfied.

Add Files and Add Folders become unavailable when the maximum
source count is reached.

Selected sources are retained between pipeline iterations.

Cancelling a native selection dialog cancels the current
copy preparation.

Invalid source selections terminate preparation rather than
starting an unsafe copy operation.


### Copy modes

| Mode | Behaviour |
|---|---|
| Skip Existing Files | Copy missing files without replacing existing files |
| Update Changed Files | Use rsync's normal size and modification-time comparison |
| Overwrite Existing Files | Force transfers even when size and modification time match |

The default configuration does not delete source files
or perform destination synchronisation deletions.

Overwrite and update operations can replace destination files.

Source overlaps, duplicate names, symbolic links, incompatible
targets and unsafe hard-linked destination files are checked
before copying.

Paths containing line breaks are unsupported.

This utility is not a complete system backup. Metadata
preservation depends on rsync and the destination filesystem.

Review configured rsync arguments before performing a copy.


### Copy logs and sessions

The default log directory is `CopyLogs/` inside the selected
destination.

It contains:

- `CopySession.json`
- `CopyProgress_*.txt`
- `CopyAudit_*.txt`

Previous numbered source fields are supported.

New sessions also include a native JSON sources list.

Resume validates the saved destination, sources and copy mode
before repeating the saved operation.

Resume does not guarantee continuation from the exact byte
position of an interrupted transfer. Existing files are
processed according to the selected copy mode.


## Stopping and restarting

Press Control+C in Terminal to interrupt an operation.

Relaunch the relevant utility, select the same destination
and choose Resume when available.

Do not disconnect drives during operation.

Both utilities use:

- Per-user application locks.
- Live progress reporting.
- Progress and audit logs.
- Persistent JSON sessions.
- Atomic session-file replacement.
- caffeinate during transfers.

Progress logs contain complete streamed command output.

Audit logs contain output matching the configured audit pattern.

Initial operation descriptions and final session summaries
are written to both logs without filtering.

Session finalisation and lock release are separate
pipeline cleanup operations.

Verify output before deleting original data.

Keep existing backups.


## Architecture

The project separates application configuration, constants,
operational functions and workflow execution.


### Bash launcher

`MacOSTools.sh` manages the Python runtime and starts the loader.

It contains no application-specific workflow logic.


### Loader

`MacOSLoader.py` provides the generic state machine.

Its responsibilities include:

- Application selection.
- User account verification.
- Dependency checking.
- Dependency installation.
- Configuration loading.
- Required field validation.
- Secondary configuration validation.
- Action selection.
- Group selection.
- Pipeline preparation.
- Plan display.
- Confirmation.
- Pipeline execution.
- Cleanup and finalisation.

The loader does not contain Apple Photos Export or File and
Folder Copy operational logic.


### Application constants

Application constants define:

- Configuration and documentation paths.
- Configuration validation rules.
- Required user accounts.
- Application dependencies.
- Menu actions.
- Plan display columns.
- Meaningful fixed implementation constants.
- Pipeline steps and execution states.
- Repeated application pipelines.

Configurable application settings are obtained from JSON
configuration files.

Application-specific workflow sequencing, conditions,
arguments and result keys are defined in the constants files.


### Operational modules

Operational modules provide reusable functions.

| Module | Responsibility |
|---|---|
| system_utils.py | Account verification and path expansion |
| json_utils.py | JSON loading and configuration validation |
| package_utils.py | Native executable checks and Homebrew package management |
| display_utils.py | Console menus, formatting and configuration help |
| state_machine_utils.py | Constants loading, argument resolution, conditions and pipeline execution |
| dialog_utils.py | Native macOS graphical dialogs |
| path_utils.py | Filesystem path and copy safety validation |
| session_utils.py | JSON session loading, storage, initialisation and finalisation |
| logging_utils.py | Timestamps, progress logs, audit logs and session summaries |
| process_utils.py | Process execution, signals and application locks |
| photos_utils.py | Apple Photos settings processing and export operations |
| copy_utils.py | File and Folder Copy settings, source processing and copy operations |

Operational modules do not import application constants.

Shared utility functions may be imported where required
to perform a cohesive operation.

Application workflow sequencing is defined by pipelines rather
than being embedded inside operational functions.

Application-specific processing functions receive arguments
and return results.

Native application dialogs are called directly by the
application pipelines.


### Coding conventions

- Reuse existing working functions before introducing replacements.
- Keep application orchestration within application pipelines.
- Pass configuration values as function arguments.
- Return results for use by subsequent pipeline steps.
- Avoid unnecessary module-to-module imports.
- Retain meaningful, reusable or extensible module constants.
- Define fixed single-use values directly where required.
- Use lowercase names for local variables.
- Use multiline imports when importing multiple functions
  from the same module.
- Separate import groups with blank lines.
- Do not insert blank lines inside function bodies.


## Pipeline execution

Pipelines are defined in the application constants files.

Each pipeline consists of three phases:

| Phase | Purpose |
|---|---|
| pre | Selection, validation and preparation |
| exec | Execution of the selected operation |
| cleanup | Session finalisation and resource release |

Each pipeline step specifies:

| Field | Purpose |
|---|---|
| phase | Pipeline phase |
| fn | Function to execute |
| args | Arguments passed to the function |
| result | Runtime context key receiving the return value |
| when | Optional execution condition |
| exit_code | Optional integer exit-code validation |

Functions return values that are stored in the runtime context
and passed to subsequent functions.

For example:

```python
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
```

The destination validation result is stored under `paths`.

The subsequent session-path operation receives the log
directory from that result.


### Argument resolution

Pipeline arguments support:

- `job`: Current job or group identifier.
- `meta`: Current configuration dictionary.
- `ctx`: Current runtime context.
- `meta.name`: Configuration field.
- `meta.name.field`: Nested configuration field.
- `ctx.name`: Previous function result.
- `ctx.name.field`: Nested function result.
- `?name`: Optional configuration field.
- Callable argument resolvers.
- Literal arguments.

Bare argument names may resolve runtime context or configuration
values. Explicit references are preferred for clarity.

Missing nested configuration or context references resolve
to None.


### Execution conditions

The optional `when` field controls whether a step executes.

Named conditions are evaluated using the truthiness of their
resolved values.

A list of conditions requires all conditions to evaluate as true.

Conditions separated by ` or ` require at least one condition
to evaluate as true.

Callable conditions are also supported.

For example:

```python
"when": "ctx.operation.new"
```

The step executes only when the selected operation requires
new application settings.


### Repeated pipelines

Repeated preparation pipelines are supported by the generic
`repeat_pipeline_steps()` function.

The repeated pipeline uses the existing pipeline executor,
runtime context and condition evaluation.

File and Folder Copy uses this functionality to repeat the
source-selection workflow until Continue is selected.

The application constants define the repeated steps and the
completion condition.

No additional pipeline fields are required.

The generic state machine contains no source-selection,
copy or photograph-specific logic.

Failures, cancellations and interruptions terminate the
repeated pipeline and propagate to the surrounding operation.


### Return values

Normal function return values are stored as runtime data.

Returning False, None or an empty collection does not
automatically indicate pipeline failure.

When `exit_code` is enabled, the function must return an integer
exit status.

A zero exit status indicates success.

A nonzero exit status indicates failure or interruption.

Exceptions are recorded as failed, cancelled or interrupted
pipeline steps as appropriate.

Normal application pipeline phases use fail-fast execution.

Cleanup attempts eligible steps even after an operation fails
or is cancelled.

Session finalisation and lock release are separate cleanup steps.


### Session management

Both applications use the shared session functions:

- `session_path()`
- `load_session()`
- `start_session()`
- `finish_session()`

Session loading distinguishes between missing, invalid and
available session data.

Application-specific functions validate saved settings.

Session files are written using atomic file replacement.

Session finalisation updates the stored completion status
and completion timestamp.

Session summary logging is performed separately using
`write_session_summary()`.


### Logging

Both applications use `prepare_logs()` to create progress
and audit log files.

The function returns the log paths, filename suffix and
logging callbacks.

The normal logging callback records streamed command output
and applies the configured audit filter.

The final logging callback records messages in both logs
without filtering.

Operation description functions return formatted text.

The pipeline passes the description to `write_log()`.

Command execution receives the prepared logging callback.

Session summary logging takes place during pipeline cleanup.


## Command-line arguments

| Argument | Purpose |
|---|---|
| --constants | Select a constants module |
| --config | Override the configuration file path |
| --action | Select an application action by title |
| --yes | Automatically confirm loader-level prompts |
| --plan-only | Display a pipeline without executing it |
| --plan | Preview a utility using its main menu number |

Native application confirmation dialogs are not bypassed
by `--yes`.


### Examples

Preview Apple Photos Export:

```bash
bash MacOSTools.sh --plan 1
```

Preview File and Folder Copy:

```bash
bash MacOSTools.sh --plan 2
```

Select a specific constants module:

```bash
bash MacOSTools.sh \
    --constants constants.ApplePhotosExportConstants
```

Select a configuration and action:

```bash
bash MacOSTools.sh \
    --constants constants.FileFolderCopyConstants \
    --config config/FileFolderCopyConfig.json \
    --action "Copy Files and Folders"
```


## Development and testing

On Linux, the launcher uses the existing Python installation
and displays pipeline previews without invoking native macOS
utilities or installing dependencies.

Preview mode is also available on macOS using `--plan`
or `--plan-only`.

Use Python 3.10 or newer for preview.

The managed production runtime is Python 3.13.


### Syntax checks

```bash
bash -n MacOSTools.sh

python3 -m compileall MacOSLoader.py constants modules
```


### Pipeline previews

```bash
bash MacOSTools.sh --plan 1

bash MacOSTools.sh --plan 2
```

Preview mode displays the top-level pipeline function names
and result keys.

Repeated pipelines appear as a call to the generic repeated
pipeline function.

Explicit pipeline previews do not execute operational functions,
native dialogs or configuration-help pipelines.

Configuration help may still be displayed using the
preview-safe help action outside explicit plan-only mode.

Syntax checks and pipeline previews do not verify application
runtime behaviour.

The tests directory is reserved for future automated tests.

Native dialogs, Homebrew package installation, actual OSXPhotos
exports and macOS rsync transfers require verification on a Mac.

The current implementation has not been certified for production use.


## License

See LICENSE.
