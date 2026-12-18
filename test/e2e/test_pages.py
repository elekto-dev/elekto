"""Every page of every real election renders."""
import pytest
from bs4 import BeautifulSoup

from test.e2e.helpers import ELECTIONS, RealElection, assert_page, sign_in, title
from test.e2e.known_failures import case


@pytest.mark.parametrize('name', [case('election page', e) for e in ELECTIONS])
def test_election_page(name, client, running):
    election, _ = running(name)
    sign_in(client, election.voters[0])

    response = client.get(election.url)

    assert_page(response)
    links = {a['href'] for a in BeautifulSoup(response.data, 'html.parser').find_all('a', href=True)}
    assert {f'{election.url}/candidates/{c}' for c in election.candidates} <= links


@pytest.mark.parametrize('name, candidate', [
    case('candidate page', e, c) for e in ELECTIONS for c in RealElection(e).candidates])
def test_candidate_page(name, candidate, client, running):
    election, _ = running(name)
    sign_in(client, election.voters[0])

    response = client.get(f'{election.url}/candidates/{candidate}')

    assert_page(response)
    assert title(response) == election.candidates[candidate]


@pytest.mark.parametrize('name', [
    case('results page', e) for e in ELECTIONS if RealElection(e).has('results.md')])
def test_results_page(name, client, running):
    election, clock = running(name)
    clock.move_to(election.completed)
    sign_in(client, election.voters[0])

    response = client.get(f'{election.url}/results/')

    assert_page(response)
    assert b'Markdown format not Correct' not in response.data
