
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go


# ==========================================
# 1. MISSING VALUE VISUALIZATION
# ==========================================

def missing_values_chart(df):

    missing = df.isnull().sum()
    missing = missing[missing > 0].sort_values(ascending=False)

    if missing.empty:
        fig = go.Figure()
        fig.add_annotation(
            text="No missing values detected!",
            showarrow=False,
            font=dict(size=18)
        )
        fig.update_layout(title="Missing Value Analysis")
        return fig

    fig = px.bar(
        x=missing.index,
        y=missing.values,
        labels={
            "x": "Columns",
            "y": "Missing Values"
        },
        title="Missing Values by Column",
        text=missing.values
    )

    fig.update_layout(
        template="plotly_white",
        xaxis_tickangle=-30
    )

    return fig


# ==========================================
# 2. DUPLICATE RECORD VISUALIZATION
# ==========================================

def duplicate_chart(df):

    duplicates = int(df.duplicated().sum())
    unique_rows = len(df) - duplicates

    fig = px.pie(
        names=["Unique Rows", "Duplicate Rows"],
        values=[unique_rows, duplicates],
        title="Dataset Duplicate Distribution",
        hole=0.5
    )

    fig.update_traces(
        textinfo="label+percent"
    )

    fig.update_layout(
        template="plotly_white"
    )

    return fig


# ==========================================
# 3. OUTLIER VISUALIZATION
# ==========================================

def outlier_chart(df):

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

        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr

        count = int(
            ((values < lower) | (values > upper)).sum()
        )

        results.append({
            "Column": str(column),
            "Outlier Count": count
        })

    if not results:
        fig = go.Figure()
        fig.add_annotation(
            text="No numerical columns available.",
            showarrow=False
        )
        fig.update_layout(title="Outlier Analysis")
        return fig

    result_df = pd.DataFrame(results)

    fig = px.bar(
        result_df,
        x="Column",
        y="Outlier Count",
        title="Outliers by Numerical Column",
        text="Outlier Count"
    )

    fig.update_layout(
        template="plotly_white"
    )

    return fig


# ==========================================
# 4. BEFORE AND AFTER CLEANING
# ==========================================

def cleaning_comparison(original_df, cleaned_df):

    comparison = pd.DataFrame({
        "Metric": [
            "Missing Values",
            "Duplicate Rows"
        ],
        "Before Cleaning": [
            int(original_df.isnull().sum().sum()),
            int(original_df.duplicated().sum())
        ],
        "After Cleaning": [
            int(cleaned_df.isnull().sum().sum()),
            int(cleaned_df.duplicated().sum())
        ]
    })

    fig = px.bar(
        comparison,
        x="Metric",
        y=["Before Cleaning", "After Cleaning"],
        barmode="group",
        title="Data Quality: Before vs After Cleaning",
        text_auto=True
    )

    fig.update_layout(
        template="plotly_white",
        yaxis_title="Number of Issues"
    )

    return fig


print("Visualization module created successfully!")
