
#!/usr/bin/env python3
"""
system_utils.py

Generic user account verification and path expansion.
"""

import os
import getpass


# ---------------------------------------------------------------------
# USER ACCOUNT
# ---------------------------------------------------------------------

def check_account(expected_user: str) -> bool:
    """Verify the current user against the required account."""
    if not expected_user:
        return True
    if expected_user == "standard":
        return os.geteuid() != 0
    if expected_user == "root":
        return os.geteuid() == 0
    current_user = getpass.getuser()
    return current_user == expected_user


# ---------------------------------------------------------------------
# PATH EXPANSION
# ---------------------------------------------------------------------

def expand_path(value: str) -> str:
    """Expand environment variables and home directory references."""
    expanded = os.path.expandvars(value)
    expanded = os.path.expanduser(expanded)
    return expanded
