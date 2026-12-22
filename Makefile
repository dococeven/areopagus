# Areopagus — developer and governance commands. See CLAUDE.md.
#
# The location and commands of the owner's governance tooling come from the
# git-ignored .governance.mk (documentation/process/GOVERNANCE_TOOLING.md).

OP_PROJECT ?= areopagus
-include .governance.mk
export OP_PROJECT GOV_DIR GOV_OBS_CHECK GOV_COMMITTEE GOV_STORY_CREATE GOV_STORY_STATE GOV_MEETING

SHELL := /bin/bash
PYTHON ?= python3
UV_RUN := uv run --locked

.DEFAULT_GOAL := help
.PHONY: help hooks obs-check lint typecheck test policy-render script-tests bundle-check \
        committee story-create story-state meeting

help: ## List the targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | sed -E 's/:.*## /\t/' | sort

# Refuses loudly until Story B1 adds pyproject.toml.
define require_pyproject
	@if [ ! -f pyproject.toml ]; then \
	  echo "event=make_refused target=$@ reason=no_pyproject (until Story B1)" >&2; exit 2; fi
endef

hooks: ## Install the pre-commit hooks
	@if ! command -v pre-commit >/dev/null 2>&1; then \
	  echo "event=make_refused target=hooks reason=pre_commit_missing hint='install pre-commit, then run make hooks again'" >&2; exit 2; fi
	pre-commit install --install-hooks

obs-check: ## Observability check of the governance tooling (every skill starts with it)
	@scripts/gov.sh obs-check

lint: ## Ruff lint and format check
	$(require_pyproject)
	$(UV_RUN) ruff check
	$(UV_RUN) ruff format --check

typecheck: ## Mypy, strict
	$(require_pyproject)
	$(UV_RUN) mypy --strict src tests

test: ## Pytest (no test calls the real model API)
	$(require_pyproject)
	$(UV_RUN) pytest

script-tests: ## Tests of the repository scripts (standard library only)
	$(PYTHON) -m unittest discover -s scripts/tests -t .

policy-render: ## Regenerate the policy blocks of .coderabbit.yaml from policy.toml
	$(PYTHON) scripts/hygiene.py policy-render --write

bundle-check: ## Validate a bundle against the bundle schema
	@echo "event=make_refused target=bundle-check reason=no_bundle_schema (until Story B1)" >&2; exit 2

# Governance targets: arguments through ARGS="...".
committee: ## Run a committee review (ARGS="...")
	@scripts/gov.sh committee $(ARGS)

story-create: ## Create a Story in the tracker (ARGS="...")
	@scripts/gov.sh story-create $(ARGS)

story-state: ## Change a Story's state (ARGS="...")
	@scripts/gov.sh story-state $(ARGS)

meeting: ## Log a committee session as a meeting (ARGS="...")
	@scripts/gov.sh meeting $(ARGS)
