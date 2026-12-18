"""
How a login listed in voters.yaml matches the login of a signed-in user.
Used by test/test_logins.py and, through the whole app, by test/e2e.

To cover a new rule, add a row here and the listed login to
elections/edge/logins/voters.yaml in elekto-dev/elekto.meta.test, then update
test/meta.zip (see CONTRIBUTING.md).
"""

LOGIN_RULES = [
    # (listed, signed in, eligible)
    ('serenity611', 'Serenity611', True),
    ('AnupamGhosh', 'anupamghosh', True),
    ('some-dashed-Login', 'SOME-DASHED-LOGIN', True),
    # Fixed by hand in voters.yaml during the 2026 Steering election:
    # kubernetes/community#9120 and #9130
    ('jeffwan', 'Jeffwan', True),
    ('TommyStarK', 'TommyStark', True),
    # Logins YAML would read as a number, boolean or null
    ('12345', '12345', True),
    ('0123', '0123', True),
    ('0123', '83', False),
    ('0x1f', '0x1F', True),
    ('0x1f', '31', False),
    ('no', 'no', True),
    ('no', 'false', False),
    ('on', 'On', True),
    ('null', 'null', True),
    ('null', 'none', False),
    # Not possible on GitHub; kept for other login sources
    ('e\u0301lodie', '\u00e9lodie', True),
    ('e\u0301lodie', '\u00c9LODIE', True),
    ('jose', 'jos\u00e9', False),
    ('Stra\u00dfe', 'STRASSE', False),
]
