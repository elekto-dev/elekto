import importlib
import tomllib
from importlib.metadata import PackageNotFoundError
from pathlib import Path
from unittest import mock

import pytest

import elekto.version


@pytest.fixture(autouse=True)
def restore_version():
    yield
    importlib.reload(elekto.version)


def test_version_comes_from_package_metadata():
    with mock.patch('importlib.metadata.version', return_value='0.8.0'):
        assert importlib.reload(elekto.version).__version__ == '0.8.0'


def test_version_falls_back_when_not_installed():
    with mock.patch('importlib.metadata.version', side_effect=PackageNotFoundError('elekto')):
        fallback = importlib.reload(elekto.version).__version__
    pyproject = tomllib.loads((Path(__file__).parent.parent / 'pyproject.toml').read_text())
    assert fallback == pyproject['tool']['setuptools_scm']['fallback_version']
