"""Reads the settings file of this computer, so nobody has to type settings before a command."""

import os
from pathlib import Path

from dotenv import dotenv_values


def load_env(path: Path):
    """A value typed before the command wins over the file. An empty line in the file means "not
    set", because `env.example` is a list of empty lines to copy. No file is fine too."""
    for name, value in dotenv_values(path).items():
        if value:
            os.environ.setdefault(name, value)


def is_on(name: str, *, otherwise: bool) -> bool:
    """A yes-or-no setting: 1 is on, 0 is off. `otherwise` is used when it is not set."""
    value = os.environ.get(name) or ("1" if otherwise else "0")
    if value not in ("0", "1"):
        raise ValueError(f"{name} must be 1 or 0.")  # a typing mistake must not switch anything
    return value == "1"
