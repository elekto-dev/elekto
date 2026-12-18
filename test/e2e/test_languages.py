"""Names and text in any language come back exactly as entered."""
import json
import os
import subprocess
import sys

import pytest
from bs4 import BeautifulSoup

from elekto import SESSION
from elekto.models.sql import Request, User
from test.controllers.utils import get_csrf_token
from test.e2e.helpers import RealElection, assert_page, cast_ballot, sign_in, sign_in_with_github, title
from test.e2e.known_failures import case

LANGUAGES = RealElection('edge/languages')


@pytest.mark.parametrize('candidate', LANGUAGES.candidates)
def test_candidate_text(candidate, client, running):
    election, _ = running('edge/languages')
    sign_in(client, election.voters[0])
    source = (election.path / f'candidate-{candidate}.md').read_text(encoding='utf-8').splitlines()
    employer = next(line.split('employer: ')[1] for line in source if 'employer: ' in line)

    response = client.get(f'{election.url}/candidates/{candidate}')

    assert title(response) == election.candidates[candidate]
    text_on_page = BeautifulSoup(response.data, 'html.parser').get_text()
    assert employer in text_on_page
    assert source[-1] in text_on_page


@pytest.mark.parametrize('page', ['', '/vote'])
def test_candidate_names_in_lists(page, client, running):
    election, _ = running('edge/languages')
    sign_in(client, election.voters[0])

    response = client.get(election.url + page)

    assert_page(response)
    text_on_page = BeautifulSoup(response.data, 'html.parser').get_text()
    assert election.config['name'] in text_on_page
    for name in election.candidates.values():
        assert name in text_on_page


@pytest.mark.db
@pytest.mark.parametrize('sample', LANGUAGES.candidates.values(), ids=LANGUAGES.candidates)
def test_display_name_at_sign_in(sample, client, stores):
    stores(sample)
    sign_in_with_github(client, 'serenity611', sample)

    SESSION.expire_all()
    assert SESSION.query(User).one().name == sample
    assert sample in BeautifulSoup(client.get('/app').data, 'html.parser').get_text()


@pytest.mark.db
@pytest.mark.parametrize('sample', LANGUAGES.candidates.values(), ids=LANGUAGES.candidates)
def test_exception_request_text(sample, client, running, stores):
    stores(sample)
    election, _ = running('edge/logins')
    sign_in(client, 'unlisted-login')
    url = f'{election.url}/exception'
    client.post(url, data={
        'csrf_token': get_csrf_token(client, url), 'name': sample, 'email': 'a@example.com',
        'chat': sample, 'description': sample, 'comments': sample})
    request_id = SESSION.query(Request).one().id

    sign_in(client, election.officers[0])
    response = client.get(f'{election.url}/admin/exception/{request_id}')

    assert_page(response)
    assert BeautifulSoup(response.data, 'html.parser').get_text().count(sample) >= 4


@pytest.mark.db
@pytest.mark.usefixtures('cheap_passphrases')
def test_profile_that_crashed_the_2025_election(client, running, stores):
    """
    Paco Xu's profile crashed Elekto 0.7 during the 2025 Steering election.
    See: https://github.com/elekto-dev/elekto/issues/162
    """
    election, clock = running('steering/2025')
    name = election.candidates['pacoxu']
    assert name == 'Paco Xu 徐俊杰'
    stores(name)

    sign_in_with_github(client, 'pacoxu', name)
    SESSION.expire_all()
    assert SESSION.query(User).one().name == name

    profile = client.get(f'{election.url}/candidates/pacoxu')
    assert title(profile) == name
    text_on_page = BeautifulSoup(profile.data, 'html.parser').get_text()
    for text in ('DaoCloud', '(2025–2027)', 'I’ve been contributing', 'early on as well'):
        assert text in text_on_page
    for page in (election.url, f'{election.url}/vote'):
        assert name in BeautifulSoup(client.get(page).data, 'html.parser').get_text()

    cast_ballot(client, election, {c: i for i, c in enumerate(election.candidates, start=1)})
    clock.move_to(election.completed)
    sign_in(client, election.officers[0])
    assert_page(client.get(f'{election.url}/admin/results'))
    results = client.get(f'{election.url}/results/')
    assert_page(results)
    assert 'Marko Mudrinić' in results.get_data(as_text=True)


@pytest.mark.parametrize('name', [
    case('non-UTF-8 host', 'edge/languages'), case('non-UTF-8 host', 'steering/2025')])
def test_files_on_a_host_without_utf8(name, e2e_meta):
    """Python picks its default encoding at startup, so this needs a new process."""
    script = (
        'import json, sys; from elekto import APP; from elekto.models import meta\n'
        'APP.config["META"]["PATH"] = sys.argv[1]\n'
        'found = meta.Election(sys.argv[2]).candidates()\n'
        'print(json.dumps({c["ID"]: c["name"] for c in found}))')
    environment = {**os.environ, 'LC_ALL': 'C', 'PYTHONUTF8': '0', 'PYTHONIOENCODING': 'utf-8'}

    result = subprocess.run(
        [sys.executable, '-c', script, str(e2e_meta), name.replace('/', '---')],
        env=environment, capture_output=True, text=True, encoding='utf-8')

    assert result.returncode == 0, result.stderr[-2000:]
    assert json.loads(result.stdout) == RealElection(name).candidates
