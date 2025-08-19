# -*- coding: utf-8 -*-
"""
Data Merging Script for Empirical Analysis

Purpose:
This script enriches a primary dataset of firm-level control variables by integrating 
additional variables from disparate sources. It is designed to construct a comprehensive panel dataset 
for econometric analysis.

Key Operations:
1.  Loads a foundational control variables dataset.
2.  Extracts 'Tangibleness' (Fixed Asset Ratio) from financial statements data (FI_T3.xlsx).
    -   Filters data to ensure consistency and reliability by selecting only consolidated, 
        annual reports from official periodic filings.
3.  Extracts 'BoardSize' from a corporate governance dataset (BDT_ManaGovAbil.xlsx).
    -   Robustly handles variations in column naming.
4.  Loads and prepares industry concentration (HHI) and marketization index (M Index) data.
5.  Merges these newly prepared variables ('Tangibleness', 'BoardSize', 'HHI', 'M_Index') 
    into the main control variables table based on firm and year identifiers.

Input Files:
-   Control_Variables_Remove_Finance_No_STPT.xlsx: The base table of control variables.
-   FI_T3.xlsx: Raw financial data, containing asset information.
-   BDT_ManaGovAbil.xlsx: Corporate governance data, containing board characteristics.
-   HHI_MIndex.xlsx: Dataset containing the Herfindahl-Hirschman Index and Marketization Index.

Output Files:
-   All_Control_Variables_Remove_Finance_No_STPT.xlsx: The final, merged dataset in Excel format for inspection.
-   All_Control_Variables_Remove_Finance_No_STPT.pkl: The final dataset in Pickle format for efficient loading in subsequent analyses.
"""

# Import necessary libraries
from pathlib import Path
import pandas as pd

# =============================================================================
# Configuration: File Paths & Load Settings
# =============================================================================
# Define paths to data files for clarity and easy modification.
PATH_FI = Path("FI_T3.xlsx")  # Path to the financial data file
PATH_GOV = Path("BDT_ManaGovAbil.xlsx")  # Path to the corporate governance data file
PATH_CTRL = Path("Control_Variables_Remove_Finance_No_STPT.xlsx") # Path to the main control variables file
PATH_HHI_M = Path("HHI_MIndex.xlsx") # Path to HHI and Marketization Index data

# Define output paths
PATH_OUT_XLSX = Path("All_Control_Variables_Remove_Finance_No_STPT.xlsx")
PATH_OUT_PKL = PATH_OUT_XLSX.with_suffix(".pkl")

# Specify rows to skip when reading Excel files. This is often necessary to
# bypass descriptive headers or notes in raw data exports from databases like CSMAR or Wind.
# Indexing is 0-based. Set to None or [] if no rows should be skipped.
SKIPROWS_FI = [1, 2]
SKIPROWS_GOV = None


# =============================================================================
# Utility Functions for Data Standardization
# =============================================================================
def normalize_accper(s: pd.Series) -> pd.Series:
    """
    Standardizes accounting period date strings to a consistent 'YYYY-MM-DD' format.
    Handles various input date formats and converts unparseable dates to NaT (Not a Time).

    Parameters:
        s (pd.Series): A pandas Series containing date strings.

    Returns:
        pd.Series: A Series with dates in 'YYYY-MM-DD' format; NaT values are handled gracefully.
    """
    dt = pd.to_datetime(s, errors="coerce")
    return dt.dt.strftime("%Y-%m-%d")


def normalize_stkcd(s: pd.Series) -> pd.Series:
    """
    Standardizes stock codes to a 6-digit string format with leading zeros.
    This ensures consistency for merging, as numeric codes (e.g., 1) and string codes ('000001')
    are treated identically. Non-numeric codes are preserved as-is.

    Parameters:
        s (pd.Series): A pandas Series containing stock codes.

    Returns:
        pd.Series: A Series with standardized 6-digit stock codes.
    """
    out = s.astype(str).str.strip()
    # Apply zero-padding only to strings that consist entirely of digits.
    mask = out.str.fullmatch(r"\d+")
    out.loc[mask] = out.loc[mask].str.zfill(6)
    return out


def to_int_safe(s: pd.Series) -> pd.Series:
    """
    Safely converts a Series to a nullable integer type (Int64).
    This function avoids errors from missing values (NaN), which are preserved.

    Parameters:
        s (pd.Series): The Series to be converted.

    Returns:
        pd.Series: A Series with Int64 dtype.
    """
    return pd.to_numeric(s, errors="coerce").astype("Int64")


def ensure_year_column(df: pd.DataFrame) -> pd.DataFrame:
    """
    Ensures a standardized 'Year' column exists in the DataFrame.
    It derives the year from date columns ('Accper', 'Enddate') if 'Year' is not
    already present, following a predefined priority.

    Parameters:
        df (pd.DataFrame): The DataFrame to process.

    Returns:
        pd.DataFrame: The DataFrame with a standardized 'Year' column.

    Raises:
        KeyError: If a 'Year' column cannot be found or derived.
    """
    if "Year" in df.columns:
        df["Year"] = to_int_safe(df["Year"])
        return df

    # Derive 'Year' from 'Accper' (Accounting Period) if available
    if "Accper" in df.columns:
        acc = normalize_accper(df["Accper"])
        df["Year"] = pd.to_datetime(acc, errors="coerce").dt.year.astype("Int64")
        return df

    # Otherwise, derive 'Year' from 'Enddate' if available
    if "Enddate" in df.columns:
        ed = pd.to_datetime(df["Enddate"], errors="coerce")
        df["Year"] = ed.dt.year.astype("Int64")
        return df

    raise KeyError("A 'Year' column is required but could not be found or derived from 'Accper' or 'Enddate'.")


def find_first_col(df: pd.DataFrame, candidates: list[str]) -> str:
    """
    Finds the first existing column from a list of candidate names, case-insensitively.
    This utility function enhances robustness by accommodating common variations or
    misspellings in column headers (e.g., 'BoardSize', 'boardsize').

    Parameters:
        df (pd.DataFrame): The DataFrame to search within.
        candidates (list[str]): An ordered list of potential column names.

    Returns:
        str: The actual name of the first matching column found.

    Raises:
        KeyError: If none of the candidate columns exist in the DataFrame.
    """
    # Create a mapping from lowercase column names to their original casing.
    lower_map = {c.lower(): c for c in df.columns}
    for cand in candidates:
        if cand.lower() in lower_map:
            return lower_map[cand.lower()]
    raise KeyError(f"None of the candidate columns were found: {candidates}")


# =============================================================================
# Data Loading and Pre-processing
# =============================================================================
# Load the raw data files into pandas DataFrames.
fi = pd.read_excel(PATH_FI, skiprows=SKIPROWS_FI) if SKIPROWS_FI else pd.read_excel(PATH_FI)
ctrl = pd.read_excel(PATH_CTRL)
gov = pd.read_excel(PATH_GOV, skiprows=SKIPROWS_GOV) if SKIPROWS_GOV else pd.read_excel(PATH_GOV)

# --- Standardize the primary control variables DataFrame ---
# This step is crucial for ensuring the merge keys are consistent across all datasets.
print("Standardizing base control variables table...")
ctrl = ctrl.rename(columns={"stkcd": "Stkcd", "year": "Year"})
ctrl["Stkcd"] = normalize_stkcd(ctrl["Stkcd"])
if "Accper" in ctrl.columns:
    ctrl["Accper"] = normalize_accper(ctrl["Accper"])
ctrl = ensure_year_column(ctrl)

# =============================================================================
# Process Financial Data (FI_T3) to Extract 'Tangibleness'
# =============================================================================
print("Processing financial data for 'Tangibleness'...")
# --- Validate required columns ---
if not all(col in fi.columns for col in ["Stkcd", "Accper", "Source", "Typrep", "F031001A"]):
    raise KeyError("FI_T3 data is missing one or more required columns: 'Stkcd', 'Accper', 'Source', 'Typrep', 'F031001A'.")

# --- Standardize key columns for filtering and merging ---
fi["Stkcd"] = normalize_stkcd(fi["Stkcd"])
fi["Accper"] = normalize_accper(fi["Accper"])
fi["Source"] = to_int_safe(fi["Source"])
fi["Typrep"] = fi["Typrep"].astype(str).str.upper()

# --- Filter data for quality and relevance ---
# We apply several criteria to isolate the most reliable data points.
mask_fi = (
    (fi["Source"] == 0) &              # 'Source == 0' selects data from periodic reports, not announcements.
    (fi["Typrep"] == "A") &            # 'Typrep == A' selects consolidated financial statements for the parent company.
    fi["Accper"].str.endswith("-12-31", na=False)  # Ensures we only use annual data as of December 31st.
)
fi_flt = fi.loc[mask_fi].copy()

# --- Extract year and resolve duplicates ---
# A firm may have multiple filings for the same year; we keep the most recent one.
fi_flt["Year"] = pd.to_datetime(fi_flt["Accper"], errors="coerce").dt.year.astype("Int64")
fi_flt = (
    fi_flt.sort_values(by=["Stkcd", "Year"])
          .drop_duplicates(subset=["Stkcd", "Year"], keep="last")
)

# --- Isolate and rename the target variable for merging ---
# 'F031001A' is the CSMAR code for Net Value of Fixed Assets / Total Assets.
fi_merge = (
    fi_flt.loc[:, ["Stkcd", "Year", "F031001A"]]
          .rename(columns={"F031001A": "Tangibleness"})
)

# =============================================================================
# Process Governance Data (BDT_ManaGovAbil) to Extract 'BoardSize'
# =============================================================================
print("Processing governance data for 'BoardSize'...")
# --- Standardize stock code ---
gov = gov.rename(columns={"Symbol": "Stkcd"})
if "Stkcd" not in gov.columns:
    raise KeyError("Governance data requires a 'Stkcd' (or 'Symbol') column.")
gov["Stkcd"] = normalize_stkcd(gov["Stkcd"])

# --- Filter for annual data ---
# Ensure that only year-end observations are used for consistency.
if "Accper" in gov.columns:
    gov["Accper"] = normalize_accper(gov["Accper"])
    gov = gov[gov["Accper"].str.endswith("-12-31", na=False)].copy()
elif "Enddate" in gov.columns:
    ed = pd.to_datetime(gov["Enddate"], errors="coerce")
    gov = gov[(ed.dt.month == 12) & (ed.dt.day == 31)].copy()

# --- Extract year and resolve duplicates ---
gov = ensure_year_column(gov)
gov = (
    gov.sort_values(by=["Stkcd", "Year"])
       .drop_duplicates(subset=["Stkcd", "Year"], keep="last")
)

# --- Isolate and rename the target variable robustly ---
# Use the utility function to find the board size column, accommodating naming variants.
board_col = find_first_col(gov, ["BoardSize", "Boardsize", "BoradSize", "board_size", "Board Size"])
gov_merge = gov.loc[:, ["Stkcd", "Year", board_col]].rename(columns={board_col: "BoardSize"})

# =============================================================================
# Process HHI and Marketization Index Data
# =============================================================================
print("Processing HHI and Marketization Index data...")
HHI_MIndex = pd.read_excel(PATH_HHI_M)

# --- Standardize merge key columns ('Stkcd' and 'Year') ---
# Ensure data types match the main control variables table to prevent merge errors.
# .astype(str) is used first because .str accessor methods work only on strings.
HHI_MIndex['Stkcd'] = HHI_MIndex['Stkcd'].astype(str).str.zfill(6)
HHI_MIndex['Year'] = HHI_MIndex['Year'].astype(int)

# =============================================================================
# Final Merge and Export
# =============================================================================
print("Merging all datasets...")
# Perform a series of left merges. This strategy ensures that all firm-year observations
# from the original control variables table ('ctrl') are preserved.
merged = ctrl.merge(fi_merge, on=["Stkcd", "Year"], how="left")
merged = merged.merge(gov_merge, on=["Stkcd", "Year"], how="left")
merged = merged.merge(HHI_MIndex, on=["Stkcd", "Year"], how="left")

# --- Export the final, enriched dataset ---
print(f"Exporting final data to {PATH_OUT_XLSX} and {PATH_OUT_PKL}...")
# Export to Excel for easy viewing and sharing.
merged.to_excel(PATH_OUT_XLSX, index=False)
# Export to Pickle for fast and efficient loading in future Python scripts.
# Protocol=4 is a modern, efficient protocol compatible with Python 3.4+.
merged.to_pickle(PATH_OUT_PKL, protocol=4)

print("Script completed successfully.")