"""The published ballots still produce the published winners."""
import re

import pandas
import pytest

from elekto.core.election import Election as CoreElection
from test.e2e.helpers import ELECTIONS, RealElection


def published_winners(election):
    """
    Candidate IDs of the winners in results.md, in order.

    Winners are the first list after the "Winner" heading, written either as
    a link to the GitHub profile or as the candidate's name.
    """
    section = re.split(r'^#+\s*Winners?\b.*$', election._read('results.md'), flags=re.MULTILINE)[1]
    entries = re.findall(r'^(?:\d+\.|-)\s+(.+?)\s*$', section, re.MULTILINE)[:election.config['no_winners']]
    ids = {name: candidate for candidate, name in election.candidates.items()}
    winners = []
    for entry in entries:
        link = re.search(r'github\.com/([\w-]+)', entry)
        winners.append(link.group(1) if link else ids[entry])
    return winners


@pytest.mark.parametrize('name', [
    e for e in ELECTIONS if RealElection(e).has('ballots.csv') and RealElection(e).has('results.md')])
def test_published_ballots_give_published_winners(name):
    election = RealElection(name)
    seats = election.config['no_winners']
    ballots = pandas.read_csv(election.path / 'ballots.csv')

    result = CoreElection.from_csv(ballots, seats).schulze()

    expected = published_winners(election)
    assert len(expected) == seats
    # ranks holds (position, [candidates]); more than one candidate is a tie
    assert [tied for _, tied in result.ranks[:seats]] == [[winner] for winner in expected]
