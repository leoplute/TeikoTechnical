VENV   = venv
PYTHON = $(VENV)/bin/python3
PIP    = $(VENV)/bin/pip

.PHONY: setup pipeline analysis dashboard

setup:
	python3 -m venv $(VENV)
	$(PIP) install -r requirements.txt

pipeline:
	$(PYTHON) load_data.py
	$(PYTHON) data_analysis.py

dashboard:
	$(VENV)/bin/streamlit run gui.py