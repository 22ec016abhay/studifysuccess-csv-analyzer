import io
import os

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
from openpyxl.drawing.image import Image as ExcelImage

st.set_page_config(page_title="CSV Data Analyzer", layout="wide")

MAX_NUMERIC_CHARTS = 6
MAX_CATEGORY_CHARTS = 6
MAX_CATEGORY_VALUES = 50   # skip columns with more distinct values (likely IDs or free text)


# ---------- FUNCTIONS ----------

def load_csv(uploaded_file):
    """Read an uploaded CSV into a DataFrame. Tries UTF-8 first, then Latin-1."""
    try:
        return pd.read_csv(uploaded_file)
    except UnicodeDecodeError:
        uploaded_file.seek(0)
        return pd.read_csv(uploaded_file, encoding="latin-1")


def split_column_types(df):
    """Return (numeric column names, all other column names)."""
    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    categorical_cols = [col for col in df.columns if col not in numeric_cols]
    return numeric_cols, categorical_cols


def overview_table(df, file_name, numeric_cols, categorical_cols, excluded_count=0):
    metrics = {
        "File name": file_name,
        "Rows": len(df),
        "Columns": df.shape[1],
        "Numeric columns": len(numeric_cols),
        "Categorical / other columns": len(categorical_cols),
        "Missing cells": int(df.isna().sum().sum()),
        "Columns with missing values": int((df.isna().sum() > 0).sum()),
        "Duplicate rows (extra copies)": int(df.duplicated().sum()),
        "Columns excluded by the user": excluded_count,
    }
    # Values are converted to text so the column has one consistent type
    return pd.DataFrame({"Metric": list(metrics.keys()), "Value": [str(v) for v in metrics.values()]})


def missing_values_table(df):
    missing = df.isna().sum()
    table = pd.DataFrame({
        "Column": missing.index.astype(str),
        "Missing": missing.values,
        "Percent": (missing.values / len(df) * 100).round(1),
    })
    return table.sort_values("Missing", ascending=False).reset_index(drop=True)


def duplicate_summary(df):
    """Return a small summary table and the rows involved in duplication."""
    extra_copies = int(df.duplicated().sum())
    rows_involved = int(df.duplicated(keep=False).sum())
    summary = pd.DataFrame({
        "Metric": ["Duplicate rows (extra copies)", "Rows involved in duplicates", "Extra copies as % of all rows"],
        "Value": [extra_copies, rows_involved, round(extra_copies / len(df) * 100, 1)],
    })
    duplicate_rows = df[df.duplicated(keep=False)]
    return summary, duplicate_rows


def numeric_summary(df, numeric_cols):
    if not numeric_cols:
        return pd.DataFrame()
    return df[numeric_cols].describe().T.round(2)


def categorical_summary(df, categorical_cols):
    columns = ["Column", "Unique values", "Most common", "Count of most common", "Percent of rows", "Missing"]
    rows = []
    for col in categorical_cols:
        counts = df[col].value_counts()
        if counts.empty:
            top_value, top_count = "", 0
        else:
            top_value, top_count = counts.index[0], int(counts.iloc[0])
        rows.append([
            str(col),
            int(df[col].nunique()),
            str(top_value),
            top_count,
            round(top_count / len(df) * 100, 1),
            int(df[col].isna().sum()),
        ])
    return pd.DataFrame(rows, columns=columns)


# --- Charts: each function returns a figure, or None if there is nothing to draw ---

def chart_missing(df):
    missing = df.isna().sum()
    missing = missing[missing > 0]
    if missing.empty:
        return None
    fig, ax = plt.subplots(figsize=(7, 4))
    missing.sort_values().plot(kind="barh", ax=ax, color="#b04a4a")
    ax.set_title("Missing Values by Column")
    ax.set_xlabel("Number of missing values")
    ax.set_ylabel("Column")
    fig.tight_layout()
    return fig


def chart_histogram(df, column):
    data = df[column].dropna()
    if data.empty:
        return None
    fig, ax = plt.subplots(figsize=(7, 4))
    data.plot(kind="hist", bins=20, ax=ax, color="#2f5d8a", edgecolor="white")
    ax.set_title(f"Distribution of {column}")
    ax.set_xlabel(str(column))
    ax.set_ylabel("Number of rows")
    fig.tight_layout()
    return fig


def chart_top_values(df, column):
    counts = df[column].value_counts().head(10)
    counts.index = [str(value)[:35] for value in counts.index]   # shorten long labels
    fig, ax = plt.subplots(figsize=(7, 4))
    counts.plot(kind="barh", ax=ax, color="#3a8f6b")
    ax.invert_yaxis()
    ax.bar_label(ax.containers[0], padding=2)
    ax.set_title(f"Top Values of {column}")
    ax.set_xlabel("Number of rows")
    ax.set_ylabel(str(column))
    fig.tight_layout()
    return fig


def chart_correlation(df, numeric_cols):
    cols = numeric_cols[:10]
    if len(cols) < 2:
        return None
    corr = df[cols].corr()
    if corr.isna().all().all():
        return None
    fig, ax = plt.subplots(figsize=(6, 5))
    image = ax.imshow(corr, cmap="coolwarm", vmin=-1, vmax=1)
    ax.set_xticks(range(len(cols)))
    ax.set_yticks(range(len(cols)))
    ax.set_xticklabels([str(c) for c in cols], rotation=45, ha="right")
    ax.set_yticklabels([str(c) for c in cols])
    for i in range(len(cols)):
        for j in range(len(cols)):
            ax.text(j, i, f"{corr.iloc[i, j]:.2f}", ha="center", va="center", fontsize=8)
    fig.colorbar(image, ax=ax)
    ax.set_title("Correlation Between Numeric Columns")
    fig.tight_layout()
    return fig


def build_charts(df, numeric_cols, categorical_cols):
    """Create a list of (title, figure) pairs chosen automatically from the column types."""
    charts = []

    fig = chart_missing(df)
    if fig is not None:
        charts.append(("Missing values", fig))

    for column in numeric_cols[:MAX_NUMERIC_CHARTS]:
        fig = chart_histogram(df, column)
        if fig is not None:
            charts.append((f"Distribution of {column}", fig))

    category_charts = 0
    for column in categorical_cols:
        if category_charts >= MAX_CATEGORY_CHARTS:
            break
        unique_count = df[column].nunique()
        if unique_count < 2 or unique_count > MAX_CATEGORY_VALUES or unique_count == len(df):
            continue
        charts.append((f"Top values of {column}", chart_top_values(df, column)))
        category_charts += 1

    fig = chart_correlation(df, numeric_cols)
    if fig is not None:
        charts.append(("Correlation", fig))

    return charts


# --- Excel report ---

def figure_to_png(fig):
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=100, bbox_inches="tight")
    buffer.seek(0)
    return buffer


def autofit_columns(sheet):
    for column_cells in sheet.columns:
        longest = max(len(str(cell.value)) if cell.value is not None else 0 for cell in column_cells)
        sheet.column_dimensions[column_cells[0].column_letter].width = min(longest + 2, 60)


def build_excel_report(df, file_name, numeric_cols, categorical_cols, charts, excluded_count=0):
    """Return the Excel report as bytes."""
    output = io.BytesIO()
    image_buffers = []   # must stay alive until the workbook is saved

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        overview_table(df, file_name, numeric_cols, categorical_cols, excluded_count).to_excel(
            writer, sheet_name="Dataset Overview", index=False)

        missing_values_table(df).to_excel(writer, sheet_name="Missing Values", index=False)

        summary, duplicate_rows = duplicate_summary(df)
        summary.to_excel(writer, sheet_name="Duplicate Analysis", index=False)
        if not duplicate_rows.empty:
            # Row numbers only, not the data itself (the data may contain personal information)
            row_numbers = pd.DataFrame({"Row number in the CSV file (header is row 1)": [i + 2 for i in duplicate_rows.index]})
            row_numbers.to_excel(writer, sheet_name="Duplicate Analysis", index=False, startrow=len(summary) + 3)

        stats = numeric_summary(df, numeric_cols)
        if stats.empty:
            pd.DataFrame({"Note": ["No numeric columns found."]}).to_excel(
                writer, sheet_name="Descriptive Statistics", index=False)
        else:
            stats.rename_axis("Column").reset_index().to_excel(
                writer, sheet_name="Descriptive Statistics", index=False)

        categories = categorical_summary(df, categorical_cols)
        if categories.empty:
            pd.DataFrame({"Note": ["No categorical columns found."]}).to_excel(
                writer, sheet_name="Categorical Summary", index=False)
        else:
            categories.to_excel(writer, sheet_name="Categorical Summary", index=False)

        for sheet in writer.book.worksheets:
            autofit_columns(sheet)

        if charts:
            chart_sheet = writer.book.create_sheet("Charts")
            row = 1
            for title, fig in charts:
                chart_sheet.cell(row=row, column=1, value=title)
                buffer = figure_to_png(fig)
                image_buffers.append(buffer)
                chart_sheet.add_image(ExcelImage(buffer), f"A{row + 1}")
                row += 30

    return output.getvalue()


# ---------- APP ----------

st.title("CSV Data Analyzer")
st.write("Upload any CSV file to get a quick data-quality check, summary statistics, charts and an Excel report.")

uploaded_file = st.file_uploader("Upload a CSV file", type=["csv"])

if uploaded_file is None:
    st.info("Upload a CSV file to begin.")
    st.stop()

try:
    df = load_csv(uploaded_file)
except pd.errors.EmptyDataError:
    st.error("This file is empty. Please upload a CSV that contains data.")
    st.stop()
except pd.errors.ParserError:
    st.error("This file could not be read as a CSV. Check that it is a properly formatted CSV file.")
    st.stop()
except Exception as error:
    st.error(f"Something went wrong while reading the file: {error}")
    st.stop()

if df.empty:
    st.warning("The file has column names but no rows of data.")
    st.stop()

st.sidebar.header("Privacy")
excluded_columns = st.sidebar.multiselect(
    "Columns to exclude from everything (e.g. names, emails, phone numbers)",
    options=df.columns.tolist(),
)
df = df.drop(columns=excluded_columns)
if df.shape[1] == 0:
    st.warning("All columns are excluded. Remove at least one column from the exclusion list.")
    st.stop()

numeric_cols, categorical_cols = split_column_types(df)

tab_overview, tab_preview, tab_quality, tab_stats, tab_charts, tab_report = st.tabs([
    "Overview", "Dataset Preview", "Data Quality", "Descriptive Statistics", "Visualisations", "Download Report",
])

with tab_overview:
    st.subheader("Overview")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Rows", len(df))
    col2.metric("Columns", df.shape[1])
    col3.metric("Numeric columns", len(numeric_cols))
    col4.metric("Categorical / other columns", len(categorical_cols))
    st.dataframe(overview_table(df, uploaded_file.name, numeric_cols, categorical_cols, len(excluded_columns)), hide_index=True)

with tab_preview:
    st.subheader("Dataset Preview")
    rows_to_show = st.number_input("Rows to show", min_value=1, max_value=len(df), value=min(10, len(df)))
    st.dataframe(df.head(int(rows_to_show)))
    st.write("Column types detected:")
    st.dataframe(pd.DataFrame({"Column": df.columns.astype(str), "Type": df.dtypes.astype(str).values}), hide_index=True)

with tab_quality:
    st.subheader("Missing Values")
    missing_table = missing_values_table(df)
    if missing_table["Missing"].sum() == 0:
        st.success("No missing values found.")
    else:
        st.dataframe(missing_table, hide_index=True)

    st.subheader("Duplicate Rows")
    summary, duplicate_rows = duplicate_summary(df)
    st.dataframe(summary, hide_index=True)
    if excluded_columns:
        st.caption("Duplicates are checked using only the columns you kept. Rows can look identical here even if "
                   "they differed in an excluded column.")
    if duplicate_rows.empty:
        st.success("No exact duplicate rows found.")
    else:
        st.write("Rows involved in duplication:")
        st.dataframe(duplicate_rows)

with tab_stats:
    st.subheader("Numeric Columns")
    stats = numeric_summary(df, numeric_cols)
    if stats.empty:
        st.info("No numeric columns found.")
    else:
        st.dataframe(stats)

    st.subheader("Categorical Columns")
    categories = categorical_summary(df, categorical_cols)
    if categories.empty:
        st.info("No categorical columns found.")
    else:
        st.dataframe(categories, hide_index=True)

with tab_charts:
    st.subheader("Visualisations")
    charts = build_charts(df, numeric_cols, categorical_cols)
    if not charts:
        st.info("Nothing suitable to chart for this file.")
    for title, fig in charts:
        st.markdown(f"**{title}**")
        st.pyplot(fig)
        plt.close(fig)

with tab_report:
    st.subheader("Download Report")
    report_key = (uploaded_file.name, tuple(excluded_columns), df.shape)

    if st.button("Generate Excel report"):
        report_charts = []
        try:
            report_charts = build_charts(df, numeric_cols, categorical_cols)
            st.session_state["report_bytes"] = build_excel_report(
                df, uploaded_file.name, numeric_cols, categorical_cols, report_charts, len(excluded_columns))
            st.session_state["report_key"] = report_key
        except Exception as error:
            st.error(f"The report could not be created: {error}")
        finally:
            for _, fig in report_charts:
                plt.close(fig)

    if st.session_state.get("report_key") == report_key:
        report_name = os.path.splitext(uploaded_file.name)[0] + "_analysis_report.xlsx"
        st.download_button(
            "Download Excel report",
            data=st.session_state["report_bytes"],
            file_name=report_name,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
    else:
        st.caption("Click the button above to build the report, then download it.")