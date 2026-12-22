
import pandas as pd
import numpy as np
import io
import zipfile


# ==========================================
# 1. LOAD CSV OR ZIP FILE
# ==========================================

def load_dataset(file_name, file_content, csv_member=None):

    if file_name.lower().endswith(".zip"):

        with zipfile.ZipFile(io.BytesIO(file_content)) as archive:

            csv_files = [
                name for name in archive.namelist()
                if name.lower().endswith(".csv")
                and not name.startswith("__MACOSX/")
            ]

            if not csv_files:
                raise ValueError("No CSV files found in ZIP archive.")

            if csv_member is None:
                csv_member = csv_files[0]

            if csv_member not in csv_files:
                raise ValueError("Selected CSV not found in archive.")

            content = archive.read(csv_member)

    elif file_name.lower().endswith(".csv"):
        content = file_content

    else:
        raise ValueError("Only CSV and ZIP files are supported.")

    try:
        df = pd.read_csv(io.BytesIO(content), encoding="utf-8-sig")
    except UnicodeDecodeError:
        df = pd.read_csv(io.BytesIO(content), encoding="cp1252")

    if df.empty:
        raise ValueError("The uploaded dataset is empty.")

    return df


# ==========================================
# 2. DATASET OVERVIEW
# ==========================================

def dataset_overview(df):

    return {
        "total_rows": int(df.shape[0]),
        "total_columns": int(df.shape[1]),
        "total_cells": int(df.size),
        "missing_values": int(df.isnull().sum().sum()),
        "duplicate_rows": int(df.duplicated().sum()),
        "memory_usage_kb": round(
            df.memory_usage(deep=True).sum() / 1024, 2
        )
    }


# ==========================================
# 3. MISSING VALUE ANALYSIS
# ==========================================

def missing_value_analysis(df):

    results = []

    for column in df.columns:

        count = int(df[column].isnull().sum())

        results.append({
            "column": str(column),
            "missing_count": count,
            "missing_percentage": round(
                (count / len(df)) * 100, 2
            )
        })

    return results


# ==========================================
# 4. DUPLICATE ANALYSIS
# ==========================================

def duplicate_analysis(df):

    duplicate_count = int(df.duplicated().sum())

    return {
        "duplicate_count": duplicate_count,
        "duplicate_percentage": round(
            (duplicate_count / len(df)) * 100, 2
        )
    }


# ==========================================
# 5. DATA TYPE ANALYSIS
# ==========================================

def datatype_analysis(df):

    results = []

    for column in df.columns:

        results.append({
            "column": str(column),
            "data_type": str(df[column].dtype),
            "unique_values": int(df[column].nunique()),
            "null_values": int(df[column].isnull().sum())
        })

    return results


# ==========================================
# 6. OUTLIER DETECTION (IQR METHOD)
# ==========================================

def outlier_analysis(df):

    results = []

    numerical_columns = df.select_dtypes(
        include=np.number
    ).columns

    for column in numerical_columns:

        values = df[column].dropna()

        if values.empty:
            continue

        q1 = values.quantile(0.25)
        q3 = values.quantile(0.75)

        iqr = q3 - q1

        lower_limit = q1 - (1.5 * iqr)
        upper_limit = q3 + (1.5 * iqr)

        outlier_count = int(
            ((values < lower_limit) |
             (values > upper_limit)).sum()
        )

        results.append({
            "column": str(column),
            "q1": float(q1),
            "q3": float(q3),
            "iqr": float(iqr),
            "lower_limit": float(lower_limit),
            "upper_limit": float(upper_limit),
            "outlier_count": outlier_count,
            "outlier_percentage": round(
                (outlier_count / len(values)) * 100, 2
            )
        })

    return results


# ==========================================
# 7. COMPLETE DATA QUALITY REPORT
# ==========================================

def analyze_dataframe(df):

    if df.empty:
        raise ValueError("Dataset cannot be empty.")

    report = {
        "overview": dataset_overview(df),
        "missing_values": missing_value_analysis(df),
        "duplicates": duplicate_analysis(df),
        "data_types": datatype_analysis(df),
        "outliers": outlier_analysis(df)
    }

    return report


# ==========================================
# 8. AUTOMATED DATA CLEANING
# ==========================================

def clean_dataframe(df, missing_strategy="median_mode"):

    cleaned_df = df.copy()

    original_rows = len(cleaned_df)

    # Remove duplicate rows
    cleaned_df = cleaned_df.drop_duplicates()

    duplicates_removed = original_rows - len(cleaned_df)

    # Handle missing values
    if missing_strategy == "drop":
        cleaned_df = cleaned_df.dropna()

    elif missing_strategy == "median_mode":

        for column in cleaned_df.columns:

            if not cleaned_df[column].isnull().any():
                continue

            if pd.api.types.is_numeric_dtype(
                cleaned_df[column]
            ):
                median = cleaned_df[column].median()

                if pd.notna(median):
                    cleaned_df[column] = (
                        cleaned_df[column].fillna(median)
                    )

            else:
                mode = cleaned_df[column].mode()

                if not mode.empty:
                    cleaned_df[column] = (
                        cleaned_df[column].fillna(mode.iloc[0])
                    )

    elif missing_strategy == "none":
        pass

    else:
        raise ValueError("Invalid missing value strategy.")

    cleaning_summary = {
        "original_rows": int(original_rows),
        "cleaned_rows": int(len(cleaned_df)),
        "duplicates_removed": int(duplicates_removed),
        "remaining_missing_values": int(
            cleaned_df.isnull().sum().sum()
        )
    }

    return cleaned_df, cleaning_summary
 

# ==========================================
# 9. DATA QUALITY SCORE
# ==========================================

def calculate_quality_score(df):

    if df.empty:
        raise ValueError("Dataset cannot be empty.")

    total_cells = df.size
    total_rows = len(df)

    missing_percentage = (
        df.isnull().sum().sum() / total_cells
    ) * 100

    duplicate_percentage = (
        df.duplicated().sum() / total_rows
    ) * 100

    numerical_columns = df.select_dtypes(
        include=np.number
    ).columns

    total_numeric_values = 0
    total_outliers = 0

    for column in numerical_columns:

        values = df[column].dropna()

        if values.empty:
            continue

        q1 = values.quantile(0.25)
        q3 = values.quantile(0.75)
        iqr = q3 - q1

        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr

        total_outliers += int(
            ((values < lower) | (values > upper)).sum()
        )

        total_numeric_values += len(values)

    outlier_percentage = (
        total_outliers / total_numeric_values * 100
        if total_numeric_values else 0
    )

    missing_score = 40 * (1 - missing_percentage / 100)
    duplicate_score = 30 * (1 - duplicate_percentage / 100)
    outlier_score = 30 * (1 - outlier_percentage / 100)

    quality_score = round(
        missing_score + duplicate_score + outlier_score, 2
    )

    return {
        "quality_score": quality_score,
        "grade": (
            "Excellent" if quality_score >= 90 else
            "Good" if quality_score >= 75 else
            "Fair" if quality_score >= 50 else
            "Poor"
        ),
        "missing_percentage": round(missing_percentage, 2),
        "duplicate_percentage": round(duplicate_percentage, 2),
        "outlier_percentage": round(outlier_percentage, 2)
    }
