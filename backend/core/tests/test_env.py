import os

import pytest
from django.conf import settings

from config.env import load_env


@pytest.fixture
def load(tmp_path, monkeypatch):
    """load("A=1", typed={"B": "2"}) gives the environment after reading a file with that text."""

    def run(text, typed=None):
        path = tmp_path / "settings-file"
        if text is not None:
            path.write_text(text)
        with monkeypatch.context() as patch:
            patch.setattr(os, "environ", dict(typed or {}))
            load_env(path)
            return os.environ

    return run


def test_values_come_from_the_file(load):
    assert load("# a comment\nMIFOS_MODE=live\n") == {"MIFOS_MODE": "live"}


def test_a_value_typed_before_the_command_wins(load):
    assert load("MIFOS_MODE=live\n", typed={"MIFOS_MODE": "mock"}) == {"MIFOS_MODE": "mock"}


def test_an_empty_line_means_not_set(load):
    assert load("DJANGO_DEBUG=\nDJANGO_SECRET_KEY=\n") == {}


def test_no_file_is_fine(load):
    assert load(None) == {}


def test_tests_never_use_the_real_mifos():
    assert settings.MIFOS_MODE == "mock"
