PY ?= python3

.PHONY: install demo sql html serve test lint notebooks

install:            ## install requirements
	$(PY) -m pip install -q -r requirements-dev.txt

demo: install sql html serve   ## everything: queries, dashboard, local server

sql:                ## run the 12 business questions and write sql/results/*.md
	$(PY) -m observatory.run_sql

html:               ## rebuild the static dashboard (docs/index.html)
	$(PY) site/build.py

serve:              ## open the dashboard at http://localhost:8000
	@echo "Dashboard: http://localhost:8000" && cd docs && $(PY) -m http.server 8000

test:               ## run the test suite
	$(PY) -m pytest -q

lint:               ## static checks
	$(PY) -m ruff check .

notebooks:          ## re-execute the notebooks in place
	cd notebooks && $(PY) -m jupyter nbconvert --to notebook --execute --inplace *.ipynb
