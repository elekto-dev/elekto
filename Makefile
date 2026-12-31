PYTHON:=.venv/bin/python
PYTEST:=.venv/bin/py.test
COV:=.venv/bin/coverage

.PHONY: clean venv lock run test cov test-build test-docker test-docker-notty integration_tests
clean:
	rm -rf .venv

venv: clean
	uv sync --group test

# Regenerate uv.lock and the hashed requirements files the Docker image installs.
lock:
	uv lock
	uv export --frozen --quiet --all-extras --no-emit-project -o requirements/main.txt
	uv export --frozen --quiet --all-extras --no-emit-project --group test -o requirements/test.txt
	uv export --frozen --quiet --only-group integration -o requirements/integration.txt

run:
	$(PYTHON) console --run

test:
	$(PYTEST) test

cov:
	$(COV) run -m pytest test || true
	$(COV) html
	open htmlcov/index.html

test-build:
	docker build . -t elekto-test --target test

test-docker: test-build
	docker run -it --rm --entrypoint=./test-entrypoint.sh elekto-test

test-docker-notty: test-build
	docker run --rm --entrypoint=./test-entrypoint.sh elekto-test

# A separate project name keeps test data out of the development database.
INTEGRATION:=docker compose -p elekto-integration --profile integration-tests

integration_tests:
	$(INTEGRATION) build elekto integration_tests
	$(INTEGRATION) run --rm integration_tests; status=$$?; $(INTEGRATION) down -v; exit $$status
