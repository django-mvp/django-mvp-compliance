# Contributing to django-mvp-compliance

## Setting up

```bash
uv sync                              # the environment
uv run pre-commit install            # lint, format, type check on each commit
uv run pytest                        # the tests
uv run python manage.py build_docs   # then: uv run python manage.py seed_demo
uv run python manage.py runserver    # the demo, see docs/how-to/use-the-demo.md
```

`uv run sphinx-build -W --keep-going -b html docs docs/_build/html` builds the documentation and
fails on a warning. The demo has its own tests: `uv run pytest -c tests_demo/pytest.ini tests_demo`.
The [demo guide](docs/how-to/use-the-demo.md) says who to sign in as.

## Recording a change

Changes are recorded as a file in `changelog.d/`, not as an edit to `CHANGELOG.md`. Run `uvx --from "scriv[toml]" scriv create` and describe the change under a heading such as `### Added`, `### Changed` or `### Fixed`. Releasing collects the files into `CHANGELOG.md`. A change only contributors see, such as the
development lock file or how CI runs, gets no entry. A change to what a project that installs the
package needs, such as a higher floor for django-mvp, always does.

The rules every change follows are in [CONSTITUTION.md](CONSTITUTION.md), and the standards for tests, documentation and code are in [docs/contributing/standards/](docs/contributing/standards/).
