FROM python:3.13-bookworm AS deps

WORKDIR /app

# Pinned, hashed dependencies generated from uv.lock by `make lock`.
COPY requirements/main.txt requirements/
RUN pip install --require-hashes -r requirements/main.txt

# Only what the app needs, so tests stay out of the production image.
# .git is where the version is derived from.
COPY .git .git
COPY pyproject.toml README.md LICENSE config.py console entrypoint.sh utils.py uwsgi.ini ./
COPY elekto elekto

RUN pip install --no-deps -e .

FROM deps AS test

COPY requirements/test.txt requirements/
RUN pip install --require-hashes -r requirements/test.txt

COPY test-entrypoint.sh ./
COPY test test

USER 10017

RUN mkdir /tmp/app
RUN touch /tmp/app/test.db
ENV DB_PATH=/tmp/app/test.db

CMD ["./test-entrypoint.sh"]

# Browser tests. They only talk to Elekto over HTTP, so the app isn't installed here.
FROM python:3.13-bookworm AS integration-test

WORKDIR /tests

COPY requirements/integration.txt requirements/
RUN pip install --require-hashes -r requirements/integration.txt
RUN playwright install --with-deps chromium

COPY integration_tests/tests .

CMD ["pytest", "."]

# Last stage, so a build without --target produces the production image.
FROM deps AS base

USER 10017

ENTRYPOINT ["./entrypoint.sh"]
