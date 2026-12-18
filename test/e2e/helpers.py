import re
import tempfile
import zipfile
from contextlib import contextmanager
from datetime import timedelta
from functools import lru_cache
from pathlib import Path
from unittest import mock

import yaml
from bs4 import BeautifulSoup

from elekto import SESSION, constants
from elekto.models.sql import User
from test.controllers.mocks import MockTokenResponse, MockUserResponse
from test.controllers.utils import get_csrf_token, provision_session

# meta.zip is a copy of elekto-dev/elekto.meta.test. pytest needs the list of
# elections to collect the tests, so unpack it on import.
_unpacked = tempfile.TemporaryDirectory()
with zipfile.ZipFile(Path(__file__).resolve().parent.parent / 'meta.zip') as _zip:
    _zip.extractall(_unpacked.name)
META = Path(_unpacked.name) / 'elekto.meta.test-main'
ELECTIONS_DIR = META / 'elections'
ELECTIONS = sorted(str(f.parent.relative_to(ELECTIONS_DIR)) for f in ELECTIONS_DIR.rglob('election.yaml'))

NO_OPINION = '100000000'  # value of "No opinion" in the voting form


@lru_cache(maxsize=None)  # the files never change during a run
class RealElection:
    """
    What the election files say, read independently of the app's own parsing
    so the tests do not repeat its mistakes.
    """

    def __init__(self, name):
        self.name = name
        self.path = ELECTIONS_DIR / name
        self.key = name.replace('/', '---')
        self.url = f'/app/elections/{self.key}'
        self.config = yaml.safe_load(self._read('election.yaml'))
        self.running = self.config['start_datetime'] + timedelta(seconds=1)
        self.completed = self.config['end_datetime'] + timedelta(seconds=1)
        # BaseLoader keeps every login as the text in the file
        self.voters = yaml.load(self._read('voters.yaml'), Loader=yaml.BaseLoader)['eligible_voters']
        self.officers = yaml.load(self._read('election.yaml'), Loader=yaml.BaseLoader)['election_officers']
        self.candidates = {}
        for file in sorted(self.path.glob('candidate*.md')):
            header = file.read_text(encoding='utf-8')
            fields = dict(re.findall(r'^(name|ID):\s*(.+?)\s*$', header, re.MULTILINE))
            self.candidates[fields['ID']] = fields['name']

    def _read(self, file):
        return (self.path / file).read_text(encoding='utf-8')

    def has(self, file):
        return (self.path / file).exists()

    def is_listed_officer(self, login):
        return login.lower() in [o.lower() for o in self.officers]


def sign_in(client, login):
    """Sign in without GitHub, reusing the user's row if there is one."""
    if login in [u.username for u in SESSION.query(User).all()]:
        with client.session_transaction() as session:
            session[constants.AUTH_STATE] = login
    else:
        provision_session(client, token=login, username=login)


@contextmanager
def github_user(login, name):
    """Replace the two GitHub calls made by the OAuth callback."""
    token = MockTokenResponse(json={'access_token': f'token-{login}'}).json()
    profile = MockUserResponse(json={'login': login, 'name': name})
    with mock.patch('authlib.oauth2.client.OAuth2Client.fetch_token', return_value=token), \
            mock.patch('requests.sessions.Session.get', return_value=profile):
        yield


def sign_in_with_github(client, login, name):
    """Sign in through the real OAuth callback."""
    with client.session_transaction() as session:
        session[constants.CSRF_STATE] = 'state'
    with github_user(login, name):
        return client.get('/oauth/github/callback?state=state')


def title(response):
    page_title = BeautifulSoup(response.data, 'html.parser').title
    return page_title.get_text(strip=True).removesuffix('| Elekto').strip() if page_title else ''


def is_error(response, code):
    # Error pages are sent as HTTP 200 until #151 is fixed, so check the page too.
    return response.status_code == code or title(response).startswith(f'{code} ')


def assert_page(response):
    """The response is a normal page, not an error page."""
    assert response.status_code == 200, response.status
    assert not re.match(r'(4\d\d|500) |Error While rendering', title(response)), title(response)


def ballot_is_shown(response):
    page = BeautifulSoup(response.data, 'html.parser')
    return bool(page.select('select[name^="candidate@"]'))


def cast_ballot(client, election, ranks, password=''):
    url = f'{election.url}/vote'
    form = {f'candidate@{candidate}': str(rank) for candidate, rank in ranks.items()}
    form.update(csrf_token=get_csrf_token(client, url), password=password)
    return client.post(url, data=form)
