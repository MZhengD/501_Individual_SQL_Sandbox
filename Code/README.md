# DataRecon Lite Code

## Install

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Run

```bash
streamlit run app.py
```

## Validate

From the repository root:

```bash
bash Code/check_core.sh   # Core tests; Streamlit may be absent
bash Code/check.sh        # Full runtime dependency check + tests
```

All source files, test files, data-generation scripts, baseline scripts, and benchmark code are located under `Code/`. Generated input data is stored under the repository-level `Dataset/`; measured outputs are stored under `Experiments/DataRecon/`.
