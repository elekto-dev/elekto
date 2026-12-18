import os
import subprocess
import sys
from datetime import datetime
from unittest import mock

import pytest
from freezegun import freeze_time

from elekto import APP
from elekto import constants
from elekto.models.meta import Election


@pytest.fixture
def election(metadir):
    return Election('name_the_app')


@mock.patch('elekto.models.meta.F.abort')
def test_election_bad_path(abort):
    APP.config['META']['PATH'] = '/fake/path'

    Election('my_cool_election')
    abort.assert_called_once_with(404)


@freeze_time('2025-05-05')
def test_election_build(election):
    assert election.election['name'] == 'Select The Name of the Application'
    assert election.election['organization'] == 'CommunityBridge'
    assert election.election['start_datetime'] == datetime(2023, 8, 2, 0, 0)
    assert election.election['end_datetime'] == datetime(2023, 8, 28, 23, 59)
    assert election.election['no_winners'] == 1
    assert election.election['allow_no_opinion'] == True
    assert election.election['delete_after'] == False
    assert election.election['show_candidate_fields'] is None
    assert election.election['election_officers'] == ['kalkayan', 'jberkus', '007vedant']
    assert election.election['eligibility'] == 'Contributors to the elections software project are eligible.'
    assert election.election['exception_description'] == 'If you\'re not a contributor and want to vote on this anyway, file for an exception.'
    assert election.election['exceptions_due'] == datetime(2023, 8, 19, 23, 59)

    assert election.election['status'] == constants.ELEC_STAT_COMPLETED
    assert election.election['key'] == 'name_the_app'
    assert election.election['description'] == ('<h1>Help Name the App!</h1>\n'
 '\n'
 '<p>The new voting and elections application is almost ready, which means '
 "it's time to choose a name for it!  The names in this election have been "
 'picked from a list of ideas supplied by Kubernetes Contributor Experience.  '
 'No more name ideas are being accepted.</p>\n')


def test_election_build_exception_due_date_default(election):
    """Test the exception's due date defaults to the election's start date."""
    del election.election['exception_due']
    election.build()
    assert election.election['exception_due'] == election.election['start_datetime']


@pytest.mark.parametrize(
    'mock_date,expected_status',
    [
        ('2023-08-01', constants.ELEC_STAT_UPCOMING),
        ('2023-08-29', constants.ELEC_STAT_COMPLETED),
        ('2023-08-27', constants.ELEC_STAT_RUNNING),
    ]
)
def test_election_status_upcoming(mock_date, expected_status, election):
    with freeze_time(mock_date):
        assert election.status() == expected_status


def test_show_fields_empty(election):
    election.election['show_candidate_fields'] = []
    assert election.showfields() == {}


def test_show_fields(election):
    election.election['show_candidate_fields'] = ['name']
    assert election.showfields() == {'name': ''}


def make_candidate(name: str, lang: str, identifier: str | None = None) -> dict:
    if identifier is None:
        identifier = name

    return {
        'name': name,
        'ID': identifier,
        'key': identifier,
        'info': [{
            'Language': lang
        }]
    }


@pytest.fixture
def candidates() -> list[dict]:
    return [
        make_candidate('delectus', 'Latin'),
        make_candidate('e6n', 'Leetspeak'),
        make_candidate('elekto', 'Esperanto'),
        make_candidate('Not CIVS', 'English', identifier='notcivs'),
        make_candidate('Ribemont', 'French', identifier='ribemont'),
    ]


def compare_candidates(candidates_a: list[dict], candidates_b: list[dict]) -> bool:
    return (
            all(candidate in candidates_b for candidate in candidates_a) and
            all(candidate in candidates_a for candidate in candidates_b)
    )


def test_candidates(election, candidates):
    assert compare_candidates(election.candidates(), candidates)


def test_candidates_orders_differ(election):
    """Assert that the candidates are ordered differently each time."""
    candidates_a = election.candidates()
    candidates_b = election.candidates()

    while candidates_b == candidates_a:
        # The chance of random.shuffle sorting in the same order multiple times in a row is slim, but never zero.
        # If this happens, repeat the population of candidates_b until random.shuffle came to a different result.
        candidates_b = election.candidates()

    assert candidates_a != candidates_b
    assert compare_candidates(candidates_a, candidates_b)


@mock.patch('elekto.models.meta.open')
def test_candidates_raises(open_mock, election):
    open_mock.side_effect = IOError

    with pytest.raises(Exception) as e:
        election.candidates()
        assert 'Invalid candidate file: candidate-delectus.md' in str(e)


@mock.patch('elekto.models.meta.F.abort')
def test_candidate_does_not_exist(abort, election):
    election.candidate('fake')
    abort.assert_called_once_with(404)


@mock.patch('elekto.models.meta.F.abort')
def test_candidate_not_a_file(abort, election, metadir):
    path = os.path.join(str(metadir), 'somedir')
    os.mkdir(path)

    os.path.exists(path)
    election.candidate('somedir')
    abort.assert_called_once_with(404)


def test_candidate(election):
    election.election['show_candidate_fields'] = ['Language']
    candidate = election.candidate('e6n')

    assert candidate['name'] == 'e6n'
    assert candidate['ID'] == 'e6n'
    assert candidate['key'] == 'e6n'
    assert candidate['info'] == [{'Language': 'Leetspeak'}]
    assert candidate['fields']['Language'] == 'Leetspeak'


def test_candidate_show_no_fields(election):
    election.election['show_candidate_fields'] = []
    candidate = election.candidate('e6n')

    assert candidate['name'] == 'e6n'
    assert candidate['ID'] == 'e6n'
    assert candidate['key'] == 'e6n'
    assert candidate['info'] == [{'Language': 'Leetspeak'}]
    assert candidate['fields'] == {}


def test_election_files_are_read_as_utf8(election):
    """
    Python picks its default encoding at startup, so this needs a new process.
    See: https://github.com/elekto-dev/elekto/issues/162
    """
    name = 'Paco Xu 徐俊杰'
    files = {
        'election.yaml': f'name: {name}\nstart_datetime: 2025-01-01 00:00:00\nend_datetime: 2025-01-02 00:00:00\n'
                         'show_candidate_fields: []\n',
        'election_desc.md': name,
        'results.md': name,
        'candidate-pacoxu.md': f'{"-" * 61}\nname: {name}\nID: pacoxu\ninfo: []\n{"-" * 61}\n\n{name}\n',
    }
    for file, content in files.items():
        with open(os.path.join(election.path, file), 'w', encoding='utf-8') as f:
            f.write(content)
    script = (
        'import sys; from elekto import APP; from elekto.models.meta import Election\n'
        'APP.config["META"]["PATH"] = sys.argv[1]\n'
        'e = Election("name_the_app"); data = e.get(); c = e.candidate("pacoxu")\n'
        'listed = next(x for x in e.candidates() if x["ID"] == "pacoxu")\n'
        'print("\\n".join([data["name"], data["description"], data["results"],'
        ' c["name"], c["description"], listed["name"]]))')
    environment = {**os.environ, 'LC_ALL': 'C', 'PYTHONUTF8': '0', 'PYTHONIOENCODING': 'utf-8'}

    result = subprocess.run(
        [sys.executable, '-c', script, APP.config['META']['PATH']],
        env=environment, capture_output=True, text=True, encoding='utf-8')

    assert result.returncode == 0, result.stderr[-2000:]
    assert result.stdout.count(name) == 6
