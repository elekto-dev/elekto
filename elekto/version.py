# Copyright 2026 The Elekto Authors
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""The running Elekto version, derived from git tags by setuptools-scm at install time."""

import tomllib
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

try:
    __version__ = version('elekto')
except PackageNotFoundError:
    # Source checkout that was never installed: use the fallback setuptools-scm would use.
    with open(Path(__file__).parent.parent / 'pyproject.toml', 'rb') as f:
        __version__ = tomllib.load(f)['tool']['setuptools_scm']['fallback_version']
