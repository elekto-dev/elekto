FROM python:3.13-bookworm AS deps

COPY --from=ghcr.io/astral-sh/uv:0.13.15@sha256:9e1afff0fa28872489c48436636abdb8b81f1a7cb4ad2052e73cb28b834f0027 /uv /bin/uv

WORKDIR /app
ENV PATH=/app/.venv/bin:$PATH

COPY pyproject.toml uv.lock /app/
RUN uv sync --frozen --all-extras --no-install-project

ADD . /app

RUN uv sync --frozen --all-extras

FROM deps AS test

RUN uv sync --frozen --all-extras --group test

USER 10017

RUN mkdir /tmp/app
RUN touch /tmp/app/test.db
ENV DB_PATH=/tmp/app/test.db

CMD ["./test-entrypoint.sh"]

# Last stage, so a build without --target produces the production image.
FROM deps AS base

USER 10017

ENTRYPOINT ["./entrypoint.sh"]
