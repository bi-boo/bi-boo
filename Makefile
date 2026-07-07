.PHONY: build build-offline check check-online test compile

build:
	python3 scripts/build_readme.py

build-offline:
	python3 scripts/build_readme.py --offline

check:
	python3 scripts/build_readme.py --check --offline

check-online:
	python3 scripts/build_readme.py --check

test:
	python3 -m unittest discover -s tests

compile:
	python3 -m py_compile scripts/build_readme.py tests/test_build_readme.py
