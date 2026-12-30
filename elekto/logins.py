# Copyright 2020 The Elekto Authors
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

"""
The only place that knows how logins are compared: how they are normalized, read
from the election files and looked up in the database.
"""

import os
import unicodedata

import yaml
from sqlalchemy import func

from elekto import APP
from elekto.models.sql import User

# BaseLoader keeps every value as text, so `0123` and `no` stay as written.
Loader = getattr(yaml, 'CBaseLoader', yaml.BaseLoader)


def normalize(login):
    """
    Return the form of a login used for comparisons. The sign-in provider's
    config says if case matters, see https://github.com/elekto-dev/elekto/issues/84

    Args:
        login (str): login as written in a file or returned by the provider

    Returns:
        str: normalized login
    """
    login = unicodedata.normalize('NFC', login)
    # GitHub is the only provider. With a second one, pass the provider in and
    # store it with each account.
    if APP.config['GITHUB']['case_sensitive_logins']:
        return login
    # Not casefold(): it would make 'Straße' and 'strasse' the same person.
    return login.lower()


def load(path, key):
    """
    Read a list of logins from a yaml file

    Args:
        path (str): location of the yaml file
        key (str): name of the list in the file

    Returns:
        set: normalized logins, empty if the file or the list is missing
    """
    if not os.path.exists(path):
        return set()

    with open(path, encoding='utf-8') as f:
        data = yaml.load(f, Loader=Loader) or {}

    # Skip malformed rows (e.g. `- a: b`) instead of failing for every voter.
    return {normalize(login) for login in data.get(key) or []
            if isinstance(login, str)}


def is_listed(login, path, key):
    """
    Check if a login is in a list of a yaml file

    Args:
        login (str): login of the signed-in user
        path (str): location of the yaml file
        key (str): name of the list in the file

    Returns:
        bool: True if the login is listed
    """
    return normalize(login) in load(path, key)


def find_user(session, login):
    """
    Find the account of a login, the oldest one if there are several

    Args:
        session (object): database session
        login (str): login returned by the provider

    Returns:
        User: existing account or None
    """
    # The database only narrows the search; normalize() decides.
    users = session.query(User).filter(
        func.lower(User.username) == func.lower(login)).order_by(User.id)
    return next((u for u in users if normalize(u.username) == normalize(login)), None)
