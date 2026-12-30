PYTHON ?= python3

.PHONY: test help clean

test:
	$(PYTHON) -m unittest discover -s tests -v

help:
	$(PYTHON) -m src --help

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
