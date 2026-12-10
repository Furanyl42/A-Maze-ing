NAME	= a_maze_ing.py
CONFIG	= config.txt
VENV	= .venv

PYTHON	= $(VENV)/bin/python
PIP	= $(VENV)/bin/pip
FLAKE8	= $(VENV)/bin/flake8
MYPY	= $(VENV)/bin/mypy
PYTEST	= $(VENV)/bin/pytest

.PHONY: all install run debug test lint lint-strict clean fclean re

all: lint

$(VENV)/bin/activate:
	python3 -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install flake8 mypy pytest build

install: $(VENV)/bin/activate
	@echo "Virtual environment ready in $(VENV)"
	@echo "Activate it with: source $(VENV)/bin/activate"

run: install
	$(PYTHON) $(NAME) $(CONFIG)

debug: install
	$(PYTHON) -m pdb $(NAME) $(CONFIG)

test: install
	$(PYTEST) -q

lint: install
	$(FLAKE8) .
	$(MYPY) . --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs

lint-strict: install
	$(FLAKE8) .
	$(MYPY) . --strict

clean:
	find . -path ./$(VENV) -prune -o -type d -name '__pycache__' -exec rm -rf {} +
	rm -rf .mypy_cache .pytest_cache

fclean: clean
	rm -rf $(VENV) build dist *.egg-info

re: fclean all
