import os
import pandas as pd

REQUIRED_COLUMNS = ['record_id', 'week_start', 'campaign', 'channel', 'spend_inr', 'leads', 'conversions']
NUMERIC_COLUMNS = ['spend_inr', 'leads', 'conversions']
OPTIONAL_NUMERIC_COLUMNS = ['impressions', 'clicks', 'attributed_revenue_inr']


def _validate_dataframe(df, source_name):
    """Validate campaign performance DataFrame structure, dates, and numeric fields."""
    if df is None or df.empty:
        raise ValueError(f"{source_name} file is empty.")

    # Normalize accidental whitespace in column names
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]

    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns in {source_name}: {missing}")

    # Validate required string/dimension columns are not all missing
    for col in ['record_id', 'campaign', 'channel']:
        if df[col].isna().any() or (df[col].astype(str).str.strip() == '').any():
            bad_count = int((df[col].isna() | (df[col].astype(str).str.strip() == '')).sum())
            raise ValueError(f"Column '{col}' in {source_name} contains {bad_count} missing or blank value(s).")
        df[col] = df[col].astype(str).str.strip()

    # Validate and parse week_start dates
    parsed_dates = pd.to_datetime(df['week_start'], errors='coerce')
    if parsed_dates.isna().any():
        bad_count = int(parsed_dates.isna().sum())
        raise ValueError(f"Column 'week_start' in {source_name} contains {bad_count} missing or invalid date value(s).")
    df['week_start'] = parsed_dates

    # Validate required numeric columns
    for col in NUMERIC_COLUMNS:
        numeric_series = pd.to_numeric(df[col], errors='coerce')
        if numeric_series.isna().any():
            bad_count = int(numeric_series.isna().sum())
            raise ValueError(f"Column '{col}' in {source_name} contains {bad_count} missing or non-numeric value(s).")
        if (numeric_series < 0).any():
            neg_count = int((numeric_series < 0).sum())
            raise ValueError(f"Column '{col}' in {source_name} contains {neg_count} negative value(s).")
        df[col] = numeric_series

    # Validate optional numeric columns if present
    for col in OPTIONAL_NUMERIC_COLUMNS:
        if col in df.columns:
            numeric_series = pd.to_numeric(df[col], errors='coerce')
            if numeric_series.isna().any():
                bad_count = int(numeric_series.isna().sum())
                raise ValueError(f"Optional column '{col}' in {source_name} contains {bad_count} missing or non-numeric value(s).")
            if (numeric_series < 0).any():
                neg_count = int((numeric_series < 0).sum())
                raise ValueError(f"Optional column '{col}' in {source_name} contains {neg_count} negative value(s).")
            df[col] = numeric_series

    return df


def validate_csv(file_path):
    """Validate CSV file structure, dates, and numeric fields."""
    if not file_path or not os.path.exists(file_path):
        raise FileNotFoundError(f"CSV file not found: {file_path}")
    df = pd.read_csv(file_path)
    return _validate_dataframe(df, "CSV")


def validate_excel(file_path):
    """Validate Excel file structure, dates, and numeric fields."""
    if not file_path or not os.path.exists(file_path):
        raise FileNotFoundError(f"Excel file not found: {file_path}")
    engine = 'openpyxl' if file_path.lower().endswith('.xlsx') else None
    df = pd.read_excel(file_path, engine=engine)
    return _validate_dataframe(df, "Excel")


def validate_pdf(file_path):
    """Validate PDF file has readable content."""
    import pdfplumber
    if not file_path or not os.path.exists(file_path):
        raise FileNotFoundError(f"PDF file not found: {file_path}")
    with pdfplumber.open(file_path) as pdf:
        if len(pdf.pages) == 0:
            raise ValueError("PDF file is empty.")
        has_text = any((page.extract_text() or "").strip() for page in pdf.pages)
        if not has_text:
            raise ValueError("PDF file contains no extractable text.")
    return True
