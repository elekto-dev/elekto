"""
Checks that fail today because of a known app bug.

Maps (check, election, detail) to the tracking issue; a detail of None covers
the whole election. The markers are strict: once the bug is fixed the suite
fails until the entry is removed.
"""
import pytest

ISSUES = 'https://github.com/elekto-dev/elekto/issues/'

KNOWN_FAILURES = {
    # `info` written as a mapping instead of a list
    ('candidate page', 'edge/logins', 'mapping-info'): ISSUES + '145',
    # show_candidate_fields empty or missing
    ('candidate page', 'name_the_app', None): ISSUES + '98',
    ('candidate page', 'steering/2023-GB', None): ISSUES + '98',
    ('candidate page', 'steering/2025-GB', None): ISSUES + '98',
    # open() without an encoding
    ('non-UTF-8 host', 'edge/languages', None): ISSUES + '162',
    ('non-UTF-8 host', 'steering/2025', None): ISSUES + '162',
}

# Names a MySQL database with the latin1 charset cannot store.
LATIN1_ISSUE = ISSUES + '162'


def known_failure(issue):
    return pytest.mark.xfail(strict=True, reason=issue)


def case(check, election, detail=None):
    """Build a parametrize case, marked when it is a known failure."""
    issue = KNOWN_FAILURES.get((check, election, detail)) or KNOWN_FAILURES.get((check, election, None))
    values = (election,) if detail is None else (election, detail)
    return pytest.param(*values, id='-'.join(values), marks=[known_failure(issue)] if issue else [])
