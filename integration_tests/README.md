# Elekto integration tests

These tests cover the GitHub login and the way GitHub usernames flow through Elekto. They drive a real
Elekto instance with Pytest and a headless Playwright browser.

Run them from the project root with `make integration_tests`. This needs only Docker.

The services are in the root `docker-compose.yml`, under the `integration-tests` profile:

- `elekto`: the production image, with `GITHUB_URL` and `GITHUB_API_URL` pointing at the mock
- `github`: a GitHub OAuth mock, image `ludovanorden/github-oauth-mock` built from
  [oduludo/github-oauth-mock](https://github.com/oduludo/github-oauth-mock), which needs `cache` (Redis)
- `integration_tests`: the tests, built from the `integration-test` stage of the root `Dockerfile`

Test dependencies are the `integration` group in `pyproject.toml`. Run `make lock` after changing them.
