"""Check the full DataRecon Lite runtime and development dependencies."""
from __future__ import annotations
import importlib
import sys

REQUIRED = ["pandas", "streamlit", "pytest", "pytest_cov"]
missing = []
print(f"Python: {sys.version.split()[0]}")
if sys.version_info < (3, 10):
    missing.append("Python >= 3.10")
for module in REQUIRED:
    try:
        imported = importlib.import_module(module)
        print(f"{module}: {getattr(imported, '__version__', 'installed')}")
    except Exception as exc:
        print(f"{module}: MISSING ({exc})")
        missing.append(module)
if missing:
    print("Missing requirements:", ", ".join(missing))
    raise SystemExit(1)
print("Full runtime environment: PASS")
