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
