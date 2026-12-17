"""Dataset loading functions."""

from pathlib import Path

import pandas as pd


def load_usgs_csv(path: Path) -> pd.DataFrame:
    """Load a USGS CSV without changing the original file."""

    if not path.exists():
        raise FileNotFoundError(f"USGS dataset not found: {path}")
    if path.suffix.lower() != ".csv":
        raise ValueError(f"Expected a CSV file, received: {path.name}")

    return pd.read_csv(path)


PHIVOLCS_REQUIRED_COLUMNS = {
    "Year",
    "Month",
    "Day",
    "Hour",
    "Minute",
    "Second",
    "North",
    "East",
    "Depth",
    "Ml",
    "Mb",
    "Ms",
    "Mw",
    "Intensity Reports",
}


def load_phivolcs_xlsx(path: Path, *, sheet_name: str | None = None) -> pd.DataFrame:
    """Load the PHIVOLCS workbook without changing the original file.

    The inspected workbook has descriptive metadata above the event table,
    a two-row intensity-scale note below its headings, and one visible sheet.
    Event rows are identified by a numeric ``Year`` value rather than by a
    hard-coded row count.
    """

    if not path.exists():
        raise FileNotFoundError(f"PHIVOLCS workbook not found: {path}")
    if path.suffix.lower() not in {".xlsx", ".xlsm"}:
        raise ValueError(f"Expected an Excel workbook, received: {path.name}")

    workbook = pd.ExcelFile(path)
    selected_sheet = sheet_name or workbook.sheet_names[0]
    if selected_sheet not in workbook.sheet_names:
        raise ValueError(
            f"Worksheet {selected_sheet!r} not found; available sheets: {', '.join(workbook.sheet_names)}"
        )

    header_row = 8
    frame = pd.read_excel(path, sheet_name=selected_sheet, header=header_row)
    frame.columns = [str(column).strip() for column in frame.columns]
    missing = sorted(PHIVOLCS_REQUIRED_COLUMNS.difference(frame.columns))
    if missing:
        raise ValueError(f"PHIVOLCS workbook is missing required columns: {', '.join(missing)}")

    event_rows = pd.to_numeric(frame["Year"], errors="coerce").notna()
    events = frame.loc[event_rows].copy()
    events.insert(0, "source_row_number", events.index.to_series() + header_row + 2)
    events.reset_index(drop=True, inplace=True)
    if events.empty:
        raise ValueError("PHIVOLCS workbook contains no event rows")
    return events
