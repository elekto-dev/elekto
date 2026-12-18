**Table of Contents**

- [Contributing guidelines](#contributing-guidelines)
    - [Terms](#terms)
    - [Code of Conduct](#code-of-conduct)
    - [Contributing a patch](#contributing-a-patch)
    - [Testing](#testing)
    - [Issue and pull request management](#issue-and-pull-request-management)

# Contributing guidelines

Anyone is welcome to contribute to Elekto!  There's still a lot of work not yet done on the project.

## Terms

All contributions to the repository must be submitted under the terms of the [Apache Public License 2.0](https://www.apache.org/licenses/LICENSE-2.0).

## Code of Conduct

The Elekto project has adopted the CNCF Code of Conduct. Refer to our [Community Code of Conduct](CODE_OF_CONDUCT.md) for details.

## Contributing a patch

1. Submit an issue describing your proposed change, or discuss it with us on Slack. We'll give feedback as soon as we can.
2. Fork the desired repository, then develop and test your code changes.
3. Submit a pull request.

## Testing

`make venv` installs the dependencies and `make test-all` runs every test. It needs Docker.

For a quick check without Docker or network access, `make test` runs the whole suite on SQLite.

`test/e2e` runs the app against every election in `test/meta.zip`, a copy of [elekto.meta.test](https://github.com/elekto-dev/elekto.meta.test). Use `.venv/bin/py.test test -m "not e2e"` to skip them.

### Updating the test elections

Change the elections in [elekto.meta.test](https://github.com/elekto-dev/elekto.meta.test) first. Once that is merged, download the new copy and commit it:

```sh
curl -fL -o test/meta.zip https://github.com/elekto-dev/elekto.meta.test/archive/refs/heads/main.zip
```

A new election is tested without changing test code.

### MySQL and Postgres

Tests use SQLite. `make test-db` runs the ones that depend on the database on MySQL and Postgres, in temporary Docker containers. If the image build cannot reach the network, add `DOCKER_BUILD_FLAGS=--network=host`.

To use a database of your own, set `TEST_DB_CONNECTION` (`mysql` or `postgresql`) and the usual `DB_*` variables. The tests drop every table, so they only run if the database name starts with `elekto_test`.

## Issue and pull request management

Anyone can comment on issues and submit reviews for pull requests.
