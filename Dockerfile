FROM python:3.13-bookworm AS deps

WORKDIR /app

# Pinned, hashed dependencies generated from uv.lock by `make lock`.
COPY requirements/main.txt requirements/
RUN pip install --require-hashes -r requirements/main.txt

ADD . /app

RUN pip install --no-deps -e .

FROM deps AS test

RUN pip install --require-hashes -r requirements/test.txt

USER 10017

RUN mkdir /tmp/app
RUN touch /tmp/app/test.db
ENV DB_PATH=/tmp/app/test.db

CMD ["./test-entrypoint.sh"]

# Last stage, so a build without --target produces the production image.
FROM deps AS base

USER 10017

ENTRYPOINT ["./entrypoint.sh"]
