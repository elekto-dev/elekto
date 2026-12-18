import shutil
from functools import partial

import pytest
from freezegun import freeze_time
from nacl import pwhash
from sqlalchemy import text

from elekto import APP, SESSION
from elekto.models import meta
from elekto.models.utils import sync

from test.e2e.helpers import META, RealElection
from test.e2e.known_failures import LATIN1_ISSUE, known_failure


def pytest_collection_modifyitems(items):
    for item in items:
        if 'test/e2e/' in item.path.as_posix():
            item.add_marker('e2e')


@pytest.fixture(scope='session')
def e2e_copy(tmp_path_factory):
    """A copy of the elections, so no test can change the ones other tests compare with."""
    return shutil.copytree(META, tmp_path_factory.mktemp('e2e') / 'meta')


@pytest.fixture()
def e2e_meta(e2e_copy, monkeypatch):
    """Point the app at the real elections."""
    monkeypatch.setitem(APP.config['META'], 'PATH', str(e2e_copy))
    return e2e_copy


@pytest.fixture()
def stores(request, client):
    """
    Return a function to call with text the test is about to store. The test
    becomes a known failure if the database is MySQL with the latin1 charset
    and cannot hold that text.
    """
    def check(value):
        if SESSION.get_bind().dialect.name != 'mysql':
            return
        if SESSION.execute(text('SELECT @@character_set_database')).scalar() != 'latin1':
            return
        try:
            value.encode('cp1252')  # what MySQL calls latin1
        except UnicodeEncodeError:
            request.node.add_marker(known_failure(LATIN1_ISSUE))

    return check


@pytest.fixture()
def e2e_db(client, e2e_meta, stores):
    """Return a function that loads one election into the database."""
    def load(name):
        election = RealElection(name)
        stores(election.config['name'])
        sync(SESSION, [meta.Election(election.key).get()])
        return election

    return load


@pytest.fixture()
def running(e2e_db):
    """Load an election and move to just after it opens."""
    with freeze_time() as clock:
        def load(name):
            election = e2e_db(name)
            clock.move_to(election.running)
            return election, clock

        yield load


@pytest.fixture()
def cheap_passphrases(monkeypatch):
    """Real ballot encryption with the lowest key-derivation cost, to keep voting tests fast."""
    argon2i = pwhash.argon2i
    monkeypatch.setattr(argon2i, 'kdf', partial(
        argon2i.kdf, opslimit=argon2i.OPSLIMIT_MIN, memlimit=argon2i.MEMLIMIT_MIN))
