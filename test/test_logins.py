import pytest

from elekto import APP, SESSION, logins
from elekto.models.sql import User
from test.login_rules import LOGIN_RULES


@pytest.mark.parametrize('listed, signed_in, eligible', LOGIN_RULES)
def test_listed_login_matches(listed, signed_in, eligible, tmp_path):
    path = tmp_path / 'voters.yaml'

    # Every rule holds in both directions.
    for in_file, user in ((listed, signed_in), (signed_in, listed)):
        path.write_text(f'eligible_voters:\n  - {in_file}\n', encoding='utf-8')
        assert logins.is_listed(user, path, 'eligible_voters') is eligible


@pytest.mark.parametrize('content', [None, '', 'other: 1\n', 'eligible_voters:\n'])
def test_missing_list_is_empty(content, tmp_path):
    path = tmp_path / 'voters.yaml'
    if content is not None:
        path.write_text(content, encoding='utf-8')

    assert logins.load(path, 'eligible_voters') == set()


def test_malformed_row_is_skipped(tmp_path):
    path = tmp_path / 'voters.yaml'
    path.write_text('eligible_voters:\n  - a: b\n  - Carson\n', encoding='utf-8')

    assert logins.load(path, 'eligible_voters') == {'carson'}


@pytest.mark.parametrize('case_sensitive', [False, True])
def test_provider_decides_if_case_matters(case_sensitive, client, tmp_path, monkeypatch):
    monkeypatch.setitem(APP.config['GITHUB'], 'case_sensitive_logins', case_sensitive)
    path = tmp_path / 'voters.yaml'
    path.write_text('eligible_voters:\n  - Ana\n', encoding='utf-8')
    SESSION.add(User(username='Ana'))
    SESSION.commit()

    assert logins.is_listed('Ana', path, 'eligible_voters')
    assert logins.find_user(SESSION, 'Ana').username == 'Ana'
    assert logins.is_listed('ana', path, 'eligible_voters') is not case_sensitive
    assert (logins.find_user(SESSION, 'ana') is None) is case_sensitive
