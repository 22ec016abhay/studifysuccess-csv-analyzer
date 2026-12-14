# Task 28: CSV Data Analyzer

A reusable Streamlit app that analyses any CSV file. No column names are hard-coded.

## Features
- Upload a CSV file
- Overview and dataset preview
- Missing-value and exact-duplicate detection
- Descriptive statistics for numeric and categorical columns
- Automatic charts (missing values, histograms, top values, correlation)
- Excel report with sheets: Dataset Overview, Missing Values, Duplicate Analysis, Descriptive Statistics, Categorical Summary and Charts
- Privacy filter: exclude columns (names, emails, phone numbers) before anything is calculated or exported

## Run
1. `python3 -m venv venv`
2. `source venv/bin/activate`
3. `pip install -r requirements.txt`
4. `streamlit run app.py`

## Test
Run `python make_test_files.py` to create sample files in `tests/`, then upload each one.
Tested with: a normal sales file, a Latin-1 encoded file, an empty file, a header-only file, a malformed file and an education-platform user dataset.

## Privacy
Excluded columns are removed before any table, chart or report is created. The duplicate sheet in the Excel report lists row numbers only, never the data.

## Limitations
- The whole file is loaded into memory, so very large files will be slow.
- Number-typed IDs and phone numbers are treated as numeric; use the exclusion filter for them.
- Dates are read as text.
- Only exact duplicates are detected, and only across the columns that were not excluded.
- Cells with several values (for example semicolon-separated subjects) are not split.
- At most 6 numeric and 6 categorical charts; categorical columns with more than 50 values are skipped.
- Charts in Excel are images, not editable Excel charts.
- Only CSV files are supported, with UTF-8 and Latin-1 encodings.