"""Voters cast ballots and an officer computes the results."""
from datetime import timedelta
from io import StringIO

import pandas
import pytest

from elekto import SESSION
from elekto.core.election import Election as CoreElection
from elekto.models.sql import Ballot, Voter
from test.controllers.utils import get_csrf_token
from test.e2e.helpers import (
    ELECTIONS, NO_OPINION, RealElection, assert_page, cast_ballot, sign_in, title)

pytestmark = [pytest.mark.db, pytest.mark.usefixtures('cheap_passphrases')]

VOTERS = 3


def officer_opens_results(client, election, clock):
    clock.move_to(election.completed)
    sign_in(client, election.officers[0])
    return client.get(f'{election.url}/admin/results')


@pytest.mark.parametrize('name', [e for e in ELECTIONS if RealElection(e).candidates])
def test_cast_and_tally(name, client, running):
    election, clock = running(name)
    ranks = {c: i for i, c in enumerate(election.candidates, start=1)}

    for login in election.voters[:VOTERS]:
        sign_in(client, login)
        response = cast_ballot(client, election, ranks)
        assert response.headers.get('Location') == f'{election.url}/confirmation'

        assert title(client.get(f'{election.url}/vote')) == 'You have already voted'

    assert SESSION.query(Voter).count() == VOTERS
    assert SESSION.query(Ballot).count() == VOTERS * len(ranks)
    assert_page(officer_opens_results(client, election, clock))


@pytest.mark.parametrize('name', [e for e in ELECTIONS if RealElection(e).config['allow_no_opinion']])
def test_ballot_with_no_opinion(name, client, running):
    election, clock = running(name)
    ranks = {c: i for i, c in enumerate(election.candidates, start=1)}
    ranks[next(reversed(ranks))] = NO_OPINION
    sign_in(client, election.voters[0])

    cast_ballot(client, election, ranks)

    assert SESSION.query(Voter).count() == 1
    assert_page(officer_opens_results(client, election, clock))


def test_downloaded_ballots_give_the_same_tally(client, running):
    """Ballots with tied ranks and "No opinion" survive the CSV download."""
    election, clock = running('steering/2025')
    first, second, third, *rest = election.candidates
    ballots = [
        {first: 1, second: 1, third: 2},
        {first: 2, second: 1, third: 2},
        {first: 1, second: NO_OPINION, third: 3},
    ]
    for login, ranks in zip(election.voters, ballots):
        sign_in(client, login)
        cast_ballot(client, election, {**dict.fromkeys(rest, NO_OPINION), **ranks})
    assert_page(officer_opens_results(client, election, clock))

    response = client.get(f'{election.url}/admin/download')

    downloaded = pandas.read_csv(StringIO(response.get_data(as_text=True)), dtype=str)
    rows = sorted(tuple(row) for row in downloaded[[first, second, third]].values)
    assert rows == [('1', '1', '2'), ('1', 'No opinion', '3'), ('2', '1', '2')]

    def places(result):
        return [(place, sorted(tied)) for place, tied in result.ranks]

    seats = election.config['no_winners']
    cast = {i: [(c, int(r)) for c, r in ranks.items() if r != NO_OPINION] for i, ranks in enumerate(ballots)}
    expected = CoreElection(list(election.candidates), cast, seats).schulze()
    assert places(CoreElection.from_csv(downloaded, seats).schulze()) == places(expected)


def test_voter_replaces_a_ballot(client, running):
    election, _ = running('steering/2025')
    first_choice = {c: i for i, c in enumerate(election.candidates, start=1)}
    second_choice = dict(zip(first_choice, reversed(first_choice.values())))
    sign_in(client, election.voters[0])
    cast_ballot(client, election, first_choice, password='a passphrase')

    def revoke(password):
        token = get_csrf_token(client, election.url)
        client.post(f'{election.url}/vote/edit', data={'csrf_token': token, 'password': password})

    revoke('wrong')
    assert SESSION.query(Voter).count() == 1
    revoke('a passphrase')
    assert (SESSION.query(Voter).count(), SESSION.query(Ballot).count()) == (0, 0)

    cast_ballot(client, election, second_choice)
    assert SESSION.query(Voter).count() == 1
    assert {b.candidate: b.rank for b in SESSION.query(Ballot)} == second_choice


@pytest.mark.parametrize('late', [False, True])
def test_exception_request_deadline(late, client, running):
    election, clock = running('steering/2025')
    clock.move_to(election.config['exception_due'] + timedelta(seconds=1 if late else -1))
    sign_in(client, 'unlisted-login')

    response = client.get(f'{election.url}/exception', follow_redirects=True)

    assert (b'Not accepting any exception request.' in response.data) == late
