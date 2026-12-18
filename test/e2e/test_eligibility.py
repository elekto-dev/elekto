"""Real voter and officer lists give the right people access."""
from types import SimpleNamespace

import flask as F
import pytest
import yaml

from elekto import APP, SESSION, logins
from elekto.middlewares import election as guards
from elekto.models import meta
from elekto.models.sql import User
from test.controllers.utils import vote
from test.e2e.helpers import (
    ELECTIONS, ELECTIONS_DIR, assert_page, ballot_is_shown, is_error, sign_in, sign_in_with_github, title)
from test.login_rules import LOGIN_RULES

UNLISTED = 'nobody-lists-this-login'


def sample(logins):
    """First, middle, last, first hyphenated and every all-digit login."""
    picked = [logins[0], logins[len(logins) // 2], logins[-1]]
    picked += [x for x in logins if '-' in x][:1]
    picked += [x for x in logins if x.isdigit()]
    return list(dict.fromkeys(picked))


@pytest.mark.parametrize('name', ELECTIONS)
def test_sampled_voters_get_the_ballot(name, client, running):
    election, _ = running(name)
    for listed in sample(election.voters):
        for login in dict.fromkeys([listed, listed.upper(), listed.swapcase()]):
            sign_in(client, login)
            assert ballot_is_shown(client.get(f'{election.url}/vote')), login


@pytest.mark.parametrize('name', ELECTIONS)
def test_unlisted_login_is_refused(name, client, running):
    election, _ = running(name)
    sign_in(client, UNLISTED)

    response = client.get(f'{election.url}/vote')

    assert title(response) == 'Not Eligible'
    assert not ballot_is_shown(response)


@pytest.mark.parametrize('name', ELECTIONS)
def test_every_listed_voter_passes_the_guard(name, e2e_meta, monkeypatch):
    """
    Runs the real voter_guard for every login. The election and its login
    lists are read once instead of once per login.
    """
    key = name.replace('/', '---')
    listed = yaml.load((ELECTIONS_DIR / name / 'voters.yaml').read_text(encoding='utf-8'),
                       Loader=yaml.BaseLoader)['eligible_voters']
    allowed = guards.voter_guard(lambda eid: 'allowed')
    checked = 0

    with APP.test_request_context():
        election = meta.Election(key)
        lists = {}
        load = logins.load
        monkeypatch.setattr(logins, 'load', lambda *a: lists[a] if a in lists else lists.setdefault(a, load(*a)))
        monkeypatch.setattr(guards, 'meta', SimpleNamespace(Election=lambda eid: election))
        monkeypatch.setattr(guards.F, 'render_template', lambda *a, **kw: 'refused')

        for login in listed:
            for variant in (login, login.upper() if login.isascii() else login):
                F.g.user = SimpleNamespace(username=variant)
                assert allowed(eid=key) == 'allowed', variant
            checked += 1
        F.g.user = SimpleNamespace(username=UNLISTED)
        assert allowed(eid=key) == 'refused'

    assert checked == len(listed) > 0


@pytest.mark.parametrize('name', ELECTIONS)
def test_only_officers_reach_the_admin_page(name, client, running):
    election, _ = running(name)
    assert election.officers
    for login in [*election.officers, election.officers[0].upper()]:
        sign_in(client, login)
        response = client.get(f'{election.url}/admin/')
        assert_page(response)

    voter = next(v for v in election.voters if not election.is_listed_officer(v))
    sign_in(client, voter)
    assert is_error(client.get(f'{election.url}/admin/'), 401)


@pytest.mark.parametrize('listed, signed_in, eligible', LOGIN_RULES)
def test_login_rules(listed, signed_in, eligible, client, running):
    election, _ = running('edge/logins')
    assert listed in election.voters, 'add the listed login to edge/logins/voters.yaml'
    sign_in(client, signed_in)

    assert ballot_is_shown(client.get(f'{election.url}/vote')) == eligible


@pytest.mark.db
def test_returning_voter_keeps_account_when_login_case_changes(client, running):
    election, _ = running('edge/logins')
    sign_in_with_github(client, 'Serenity611', 'Serenity')
    vote('Serenity611', election.key)
    assert title(client.get(f'{election.url}/vote')) == 'You have already voted'
    client.get('/logout')

    sign_in_with_github(client, 'serenity611', 'Serenity')

    assert [u.username for u in SESSION.query(User).all()] == ['Serenity611']
    assert title(client.get(f'{election.url}/vote')) == 'You have already voted'
