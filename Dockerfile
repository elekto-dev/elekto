FROM python:3.13-bookworm AS deps

# uv installs the locked dependencies. Hashes are the PyPI Linux wheels (amd64, arm64).
RUN printf '%s\n' 'uv==0.13.15 \' \
      '--hash=sha256:58264a947daa2a6da71cd7d63542c0cb3369e70aec905fa13d936d7c67c93b28 \' \
      '--hash=sha256:90cdd39dec3db716a6cfcc3b90747c380c47ec5b5996f3c68df472f58ec34e77 \' \
      '--hash=sha256:7f8d136d62775710dbcf4b00b784ffbee59151d6f6a68e5dc832505290fb4086' \
      > /tmp/uv.txt \
 && pip install --no-cache-dir --require-hashes -r /tmp/uv.txt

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
# Starts from the plain base image so uv stays out of it.
FROM python:3.13-bookworm AS base

WORKDIR /app
ENV PATH=/app/.venv/bin:$PATH

COPY --from=deps /app /app

USER 10017

ENTRYPOINT ["./entrypoint.sh"]
