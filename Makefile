.PHONY: install run debug clean lint lint-strict build-package

CONFIG ?= default_config.txt

install:
	pip install --break-system-packages --upgrade pip
	pip install --break-system-packages flake8 mypy build

run:
	python3 a_maze_ing.py $(CONFIG)

debug:
	python3 -m pdb a_maze_ing.py $(CONFIG)

clean:
	rm -rf __pycache__ .mypy_cache .pytest_cache
	find . -type d -name "__pycache__" -exec rm -rf {} +
	rm -rf build dist *.egg-info

lint:
	flake8 .
	mypy . --warn-return-any --warn-unused-ignores --ignore-missing-imports \
		--disallow-untyped-defs --check-untyped-defs

lint-strict:
	flake8 .
	mypy . --strict

# Not a mandatory target, but useful: rebuilds the mazegen-*.whl at the
# repo root from source, exactly as it will be re-checked at evaluation.
build-package:
	pip install --break-system-packages build
	python3 -m build --wheel --outdir .
