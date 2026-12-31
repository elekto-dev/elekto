# Elekto integration tests
This directory contains the integration tests for Elekto. These test focus on the integration with Github and the way
Github usernames flow through the Elekto application.

The integration tests build in a separate container. The code in the integration_tests directory is not related to the 
Elekto application code. Dependencies are _not_ shared.

## Running tests
Integration tests can be run through Docker Compose, running `make integration_tests` in the project root. This builds 
and starts all required services, including the integration tests themselves. The integration_tests service binds the 
integration tests from the host machine to the integration tests in the container, so no full rebuild is required if
the test suite changes.

### Infra
These tests require the following to be running:
- elekto
  - Change the Github endpoints in `elekto/constants.py` to:
    - GITHUB_AUTHORIZE = 'http://localhost:9000/login/oauth/authorize'
    - GITHUB_ACCESS = 'http://localhost:9000/login/oauth/access_token'
    - GITHUB_PROFILE = 'http://localhost:9000/user'
  - Start with `python console --run` (in the Elekto project).
  - Optionally also do `docker compose up` if you want to use the Postgres database it provides.
- db
  - Postgres database for Elekto to use.
- github
  - Loaded from the ludovanorden/github-oauth-mock Docker image.
  - Source code is available at https://github.com/oduludo/github-oauth-mock
  - This service requires a Redis instance to be running.
- cache
  - A Redis instance, required for the github-static-mock service.
- integration_tests
  - The integration tests themselves, running through Playwright headless browser.

### Tests
Tests runner is Pytest, headless browser testing is done using Playwright. A virtual environment is required to run the 
tests, but the Docker Compose method is recommended. Tests assume all infra runs at the default ports.
- Create the virtual env with `make venv`. This will also install dependencies.
- Run tests with `make test`.

To run tests entirely in a Docker Compose setup, run `make integration_tests` from the project root.
