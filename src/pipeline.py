"""Rebuild all analysis outputs from the raw CSV, using the current interpreter."""

import os
import subprocess
import sys
from pathlib import Path

import nbformat
from nbclient import NotebookClient
from jupyter_client.kernelspec import KernelSpecManager

from src.data_prep import CSV_PATH, DB_PATH, ROOT, load_customers, read_customers


def execute_notebook(name, kernel_name):
    path = ROOT / "notebooks" / name
    notebook = nbformat.read(path, as_version=4)
    print(f"Executing {name}", flush=True)
    NotebookClient(notebook, timeout=1200, kernel_name=kernel_name,
                   resources={"metadata": {"path": str(path.parent)}}).execute()
    nbformat.write(notebook, path)
    print(f"Completed {name}", flush=True)


def main():
    if not CSV_PATH.is_file():
        raise FileNotFoundError(f"Download the IBM Telco CSV from Kaggle to {CSV_PATH}")
    for name in ["data/processed", "models", "reports/figures", ".runtime/jupyter", ".runtime/ipython"]:
        (ROOT / name).mkdir(parents=True, exist_ok=True)
    os.environ["JUPYTER_RUNTIME_DIR"] = str(ROOT / ".runtime/jupyter")
    os.environ["IPYTHONDIR"] = str(ROOT / ".runtime/ipython")
    # A project-local kernel prevents notebooks silently using a global Python.
    from ipykernel.kernelspec import install
    install(user=False, prefix=str(ROOT / ".runtime"), kernel_name="churn-project", display_name="Churn project")
    os.environ["JUPYTER_PATH"] = str(ROOT / ".runtime/share/jupyter") + os.pathsep + os.environ.get("JUPYTER_PATH", "")
    spec = KernelSpecManager().get_kernel_spec("churn-project")
    if Path(spec.argv[0]).resolve() != Path(sys.executable).resolve():
        raise RuntimeError("Notebook kernel differs from the active Python environment.")
    print(f"Loaded {load_customers(read_customers(CSV_PATH), DB_PATH):,} customers", flush=True)
    audit = subprocess.run([sys.executable, "-m", "src.audit"], cwd=ROOT,
                           check=True, capture_output=True, text=True, encoding="utf-8")
    (ROOT / "reports/phase_01_sql_audit.txt").write_text(audit.stdout.rstrip() + "\n", encoding="utf-8")
    execute_notebook("01_eda.ipynb", "churn-project")
    subprocess.run([sys.executable, "-m", "src.features"], cwd=ROOT, check=True)
    for name in ["02_modeling.ipynb", "03_explainability.ipynb", "04_ab_test.ipynb"]:
        execute_notebook(name, "churn-project")
    subprocess.run([sys.executable, "-m", "src.verify"], cwd=ROOT, check=True)
    print("Analysis complete. Build the frontend with npm ci and npm run build in frontend/, then run python -m uvicorn src.api:app from the project root.", flush=True)


if __name__ == "__main__":
    main()
