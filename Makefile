PYTHON:=.venv/bin/python
PYTEST:=.venv/bin/py.test
COV:=.venv/bin/coverage

.PHONY: clean venv run test cov test-build test-docker
clean:
	rm -rf .venv

venv: clean
	uv sync --group test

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
