
#!/usr/bin/env python3
"""
package_utils.py

Generic macOS executable and package checking,
with package installation using Homebrew.
"""

import os
import shutil
import subprocess


# ---------------------------------------------------------------------
# CONSTANTS
# ---------------------------------------------------------------------

PACKAGE_MANAGER = "brew"

PACKAGE_MANAGER_PATHS = (
    "/opt/homebrew/bin/brew",
    "/usr/local/bin/brew",
)


# ---------------------------------------------------------------------
# PACKAGE MANAGER
# ---------------------------------------------------------------------

def get_package_manager() -> str | None:
    """Locate Homebrew on Apple Silicon or Intel macOS."""
    executable = shutil.which(PACKAGE_MANAGER)
    if executable:
        return executable
    for path in PACKAGE_MANAGER_PATHS:
        executable = shutil.which(path)
        if executable:
            return executable
    return None


# ---------------------------------------------------------------------
# PACKAGE CHECKING
# ---------------------------------------------------------------------

def check_package(package: str) -> bool:
    """Check whether an executable or Homebrew package is installed."""
    if os.path.isabs(package):
        return shutil.which(package) is not None
    executable = get_package_manager()
    if not executable:
        return False
    arguments = [
        executable,
        "list",
        "--versions",
        package,
    ]
    try:
        result = subprocess.run(
            arguments,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    except OSError:
        return False
    return result.returncode == 0


# ---------------------------------------------------------------------
# PACKAGE INSTALLATION
# ---------------------------------------------------------------------

def ensure_dependencies_installed(packages: list[str]) -> bool:
    """Install missing Homebrew packages and verify required executables."""
    if not packages:
        return True
    missing_commands = [
        package
        for package in packages
        if os.path.isabs(package)
        and shutil.which(package) is None
    ]
    if missing_commands:
        for command in missing_commands:
            print(f"[ERROR] Required executable unavailable: {command}")
        return False
    packages = [
        package
        for package in packages
        if not os.path.isabs(package)
    ]
    if not packages:
        return True
    executable = get_package_manager()
    if not executable:
        print("[ERROR] Homebrew is required but is not installed.")
        print("Installation instructions: https://brew.sh/")
        return False
    arguments = [
        executable,
        "install",
        "--",
        *packages,
    ]
    try:
        result = subprocess.run(
            arguments,
            check=False,
        )
    except OSError as error:
        print(f"[ERROR] Package installation failed: {error}")
        return False
    return result.returncode == 0
