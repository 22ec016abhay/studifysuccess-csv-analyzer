"""Build Studify_Submission.zip from the two project folders.

Run from the Studify_Internship folder:
    python make_submission.py                      (deliverables only; raw CSV is left out)
    python make_submission.py --include-raw-data   (only if your team lead wants the raw CSV)
"""
import re
import sys
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
FOLDERS = ["Task_27_EDA", "Task_28_Data_Automation"]
ZIP_PATH = ROOT / "Studify_Submission.zip"
RAW_CSV = ROOT / "Task_27_EDA" / "data" / "cleaned_data(2).csv"
PII_COLUMNS = ["Name", "Email", "Phone"]

SKIP_DIRS = {"venv", "__pycache__", ".ipynb_checkpoints", "__MACOSX", ".git"}
SKIP_FILES = {".DS_Store", ZIP_PATH.name}

# Not part of what the team lead asked for. Delete a name from these sets to include it.
LEAVE_OUT_FILES = {"README.md", "Task_27_Exploratory_Data_Analysis.html", "make_test_files.py"}
LEAVE_OUT_FOLDERS = {"data"}   # raw and intermediate data (the raw CSV has personal information)
TEXT_SUFFIXES = {".ipynb", ".html", ".txt", ".md", ".py", ".csv", ".json"}

REQUIRED_FILES = [
    "Task_27_EDA/Task_27_Exploratory_Data_Analysis.ipynb",
    "Task_27_EDA/Task_27_EDA_Report.pdf",
    "Task_27_EDA/Task_27_observations.txt",
    "Task_28_Data_Automation/app.py",
    "Task_28_Data_Automation/requirements.txt",
]
MINIMUM_COUNTS = [
    ("Task_27_EDA/visualizations", "*.png", 8),
    ("Task_28_Data_Automation/reports", "*.xlsx", 2),
    ("Task_28_Data_Automation/screenshots", "*.png", 10),
    ("Task_28_Data_Automation/tests", "*.csv", 5),
]


def files_to_pack(include_raw_data):
    """All files inside the two project folders, minus venv, caches and (optionally) the raw CSV."""
    files = []
    for folder in FOLDERS:
        for path in sorted((ROOT / folder).rglob("*")):
            relative_parts = path.relative_to(ROOT).parts
            if not path.is_file() or path.name in SKIP_FILES:
                continue
            if any(part in SKIP_DIRS for part in relative_parts):
                continue
            if path == RAW_CSV:
                if include_raw_data:
                    files.append(path)
                continue
            if path.name in LEAVE_OUT_FILES or any(part in LEAVE_OUT_FOLDERS for part in relative_parts[1:-1]):
                continue
            files.append(path)
    return files


def check_required_files():
    """Exact-case check, because a name like task_27_EDA_report.pdf is not Task_27_EDA_Report.pdf."""
    problems = []
    for required in REQUIRED_FILES:
        path = ROOT / required
        existing_names = {p.name for p in path.parent.iterdir()} if path.parent.exists() else set()
        if path.name not in existing_names:
            close = [n for n in existing_names if n.lower() == path.name.lower()]
            hint = f" (found '{close[0]}': rename it to match exactly)" if close else ""
            problems.append(f"Missing: {required}{hint}")
    for folder, pattern, minimum in MINIMUM_COUNTS:
        found = len(list((ROOT / folder).glob(pattern))) if (ROOT / folder).exists() else 0
        if found < minimum:
            problems.append(f"{folder}: expected at least {minimum} {pattern} files, found {found}")
    return problems


def load_personal_values():
    """Email and phone values, plus longer names, taken from the raw CSV (never printed)."""
    if not RAW_CSV.exists():
        return None
    raw = pd.read_csv(RAW_CSV)
    values = {"email": set(), "phone": set(), "name": set()}
    for column, key in [("Email", "email"), ("Phone", "phone"), ("Name", "name")]:
        if column in raw.columns:
            for value in raw[column].dropna().astype(str).str.strip():
                if key == "name" and len(value) < 5:
                    continue   # very short names would match ordinary words
                if value:
                    values[key].add(value)
    return values


def text_of(path):
    if path.suffix.lower() in TEXT_SUFFIXES:
        return path.read_text(encoding="utf-8", errors="ignore")
    if path.suffix.lower() == ".xlsx":
        try:
            from openpyxl import load_workbook
        except ImportError:
            print(f"  (openpyxl not installed, could not scan {path.name})")
            return ""
        workbook = load_workbook(path, read_only=True, data_only=True)
        cells = [str(c) for sheet in workbook.worksheets for row in sheet.iter_rows(values_only=True) for c in row if c is not None]
        return "\n".join(cells)
    return ""


def scan_for_personal_data(files, personal):
    """Return the files that contain a name, email or phone from the raw CSV. Values are never printed."""
    flagged = []
    for path in files:
        if path == RAW_CSV:
            continue
        text = text_of(path)
        hit = any(v in text for v in personal["email"] | personal["phone"])
        if not hit:
            hit = any(re.search(rf"\b{re.escape(name)}\b", text) for name in personal["name"])
        if hit:
            flagged.append(path.relative_to(ROOT).as_posix())
    return flagged


def main():
    include_raw_data = "--include-raw-data" in sys.argv
    force = "--force" in sys.argv

    print("1. Checking required files...")
    problems = check_required_files()
    for problem in problems:
        print("   PROBLEM:", problem)
    if not problems:
        print("   OK")

    files = files_to_pack(include_raw_data)

    print("2. Scanning for personal data (names, emails, phone numbers)...")
    personal = load_personal_values()
    flagged = []
    if personal is None:
        print("   Raw CSV not found, so the scan was skipped.")
    else:
        flagged = scan_for_personal_data(files, personal)
        for name in flagged:
            print("   PERSONAL DATA FOUND IN:", name)
        if not flagged:
            print("   OK (PDFs and images cannot be scanned: check them yourself)")

    if (problems or flagged) and not force:
        print("\nNo zip created. Fix the problems above and run again (or add --force to build anyway).")
        sys.exit(1)

    print("3. Creating", ZIP_PATH.name)
    if ZIP_PATH.exists():
        ZIP_PATH.unlink()
    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, path.relative_to(ROOT).as_posix())
    with zipfile.ZipFile(ZIP_PATH) as archive:
        assert archive.testzip() is None, "zip file is damaged"

    size_mb = ZIP_PATH.stat().st_size / 1_000_000
    print(f"   Done: {len(files)} files, {size_mb:.1f} MB -> {ZIP_PATH}")
    print("   Raw CSV included:", include_raw_data)
    if size_mb > 50:
        print("   WARNING: unusually large. Check that venv folders were not included.")


if __name__ == "__main__":
    main()