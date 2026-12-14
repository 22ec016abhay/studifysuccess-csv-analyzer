# Studify Data Analytics Internship

Two data projects from my data analytics internship at Studify: an exploratory analysis of an education-platform user dataset, and a reusable Streamlit app that analyses any CSV file.

**Live demo (Task 28):** [https://studifysuccess-csv-analyzer.streamlit.app/](https://studifysuccess-csv-analyzer.streamlit.app/)

## Projects

| Project | What it is | Folder |
|---|---|---|
| Task 27 | Exploratory data analysis (EDA) with Pandas: 9 charts, 10 evidence-based observations and a PDF report | [`Task_27_EDA`](Task_27_EDA) |
| Task 28 | CSV Data Analyzer: upload any CSV and get data-quality checks, statistics, charts and an Excel report | [`Task_28_Data_Automation`](Task_28_Data_Automation) |

## Task 27: Exploratory Data Analysis

**Dataset:** 44 user records with 7 columns (Class, Subject, Name, Email, Type, Phone, Country).

**What I did**
- Inspected and quality-checked every column: missing values, duplicates, extra spaces, inconsistent labels, and email and phone formats.
- Kept the original data untouched and worked on a cleaned copy. Possible duplicates were flagged, not deleted, because they could be one person with two roles or family members sharing a phone.
- Split semicolon-separated subjects into one row per subject. Counting the raw column gave 27 distinct values, while splitting gave 83 real subjects (139 mentions), so unsplit counts were misleading.
- Ran univariate and bivariate analysis and produced 9 charts.
- Wrote 10 observations, each backed by a count or percentage.

**Selected findings**
- Students are 35 of 44 records (79.5%), teachers 7 and parents 2.
- Classes 11 and 12 account for 36 of 44 records (81.8%).
- 9 records (20.5%) have no country, and 7 of those are students.
- 18 records (40.9%) list multiple subjects.
- No exact duplicate rows, but two records share a name and email and two share a phone number.

**Privacy:** the dataset contains names, emails and phone numbers. These were used only for duplicate and format checks and are never displayed, charted or saved in any output. The original file is not in this repository.

**Files:** [`Task_27_Exploratory_Data_Analysis.ipynb`](Task_27_EDA/Task_27_Exploratory_Data_Analysis.ipynb), [`Task_27_EDA_Report.pdf`](Task_27_EDA/Task_27_EDA_Report.pdf), [`visualizations/`](Task_27_EDA/visualizations), [`Task_27_observations.txt`](Task_27_EDA/Task_27_observations.txt)

To re-run the notebook, put the original CSV in `Task_27_EDA/data/` and install `Task_27_EDA/requirements.txt`.

## Task 28: CSV Data Analyzer

A Streamlit app with no hard-coded column names, so it works on any CSV.

**Features**
- Overview and dataset preview
- Missing-value and exact-duplicate detection
- Descriptive statistics for numeric and categorical columns
- Automatic charts: missing values, histograms, top values and a correlation heatmap
- Excel report with sheets for overview, missing values, duplicates, statistics, categorical summary and charts
- Privacy filter: exclude columns such as names, emails and phone numbers before anything is calculated or exported
- Clear error messages for empty, header-only and malformed files

| Overview | Data quality |
|---|---|
| ![Overview](Task_28_Data_Automation/screenshots/02_overview.png) | ![Data quality](Task_28_Data_Automation/screenshots/04_data_quality.png) |

| Visualisations | Report download |
|---|---|
| ![Visualisations](Task_28_Data_Automation/screenshots/06_visualisations_1.png) | ![Download report](Task_28_Data_Automation/screenshots/07_download_report.png) |

**Run locally**
```bash
cd Task_28_Data_Automation
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

**Tested with:** a normal sales file, a Latin-1 encoded file, an empty file, a header-only file, a malformed file and the education dataset. Sample files can be created with `python make_test_files.py`.

**Limitations**
- The whole file is loaded into memory, so very large files will be slow.
- Number-typed IDs and phone numbers are treated as numeric. Use the exclusion filter for them.
- Dates are read as text.
- Only exact duplicates are detected, and only across the columns that were not excluded.
- Cells containing several values (such as semicolon-separated subjects) are not split.
- At most 6 numeric and 6 categorical charts. Categorical columns with more than 50 distinct values are skipped.
- Charts in the Excel report are images, not editable Excel charts.
- Only CSV files are supported, with UTF-8 and Latin-1 encodings.

## Tech stack
Python, Pandas, NumPy, Matplotlib, Seaborn, Streamlit, openpyxl, Jupyter

## Author
**Abhay Pareek** · [LinkedIn](https://linkedin.com/in/abhaypareek) · [GitHub](https://github.com/22ec016abhay)
