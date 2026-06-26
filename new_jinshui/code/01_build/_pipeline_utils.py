from __future__ import annotations

import re
import time
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import pandas as pd


def format_seconds(seconds: float) -> str:
    seconds = max(0, int(seconds))
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    if h:
        return f"{h}h{m:02d}m{s:02d}s"
    if m:
        return f"{m}m{s:02d}s"
    return f"{s}s"


def progress_line(label: str, done: int, total: int, start_time: float) -> None:
    if total <= 0:
        return
    pct = done / total * 100
    elapsed = time.perf_counter() - start_time
    eta = elapsed / done * (total - done) if done else 0
    print(f"[{label}] {done}/{total} ({pct:5.1f}%) | elapsed {format_seconds(elapsed)} | ETA {format_seconds(eta)}")


def clean_stkcd(s: pd.Series) -> pd.Series:
    return s.astype(str).str.extract(r"(\d+)", expand=False).str.zfill(6)


def standardize_city_code(s: pd.Series) -> pd.Series:
    x = pd.to_numeric(s, errors="coerce").astype("Int64").astype(str)
    x = x.replace("<NA>", np.nan)
    return x.where(x.isna(), x.str[:4].str.pad(width=6, side="right", fillchar="0"))


def winsor(s: pd.Series, lower: float = 0.01, upper: float = 0.99) -> pd.Series:
    x = pd.to_numeric(s, errors="coerce")
    return x.clip(x.quantile(lower), x.quantile(upper))


def col_to_num(cell_ref: str) -> int:
    letters = re.match(r"([A-Z]+)", cell_ref).group(1)
    out = 0
    for ch in letters:
        out = out * 26 + (ord(ch) - ord("A") + 1)
    return out - 1


def load_shared_strings(zf: zipfile.ZipFile) -> list[str]:
    try:
        data = zf.read("xl/sharedStrings.xml")
    except KeyError:
        return []
    root = ET.fromstring(data)
    ns = {"a": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    strings = []
    for si in root.findall("a:si", ns):
        strings.append("".join(t.text or "" for t in si.findall(".//a:t", ns)))
    return strings


def sheet1_path(zf: zipfile.ZipFile) -> str:
    if "xl/worksheets/sheet1.xml" in zf.namelist():
        return "xl/worksheets/sheet1.xml"
    sheets = [n for n in zf.namelist() if n.startswith("xl/worksheets/sheet") and n.endswith(".xml")]
    if not sheets:
        raise ValueError("No worksheet XML found")
    return sorted(sheets)[0]


def cell_value(cell: ET.Element, shared: list[str]) -> object:
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    cell_type = cell.attrib.get("t")
    if cell_type == "inlineStr":
        return "".join(t.text or "" for t in cell.findall(f".//{ns}t"))
    v = cell.find(f"{ns}v")
    if v is None or v.text is None:
        return None
    raw = v.text
    if cell_type == "s":
        try:
            return shared[int(raw)]
        except Exception:
            return raw
    return raw


def read_xlsx_selected(path: Path, usecols: list[str], progress_label: str | None = None, progress_every: int = 50000) -> pd.DataFrame:
    """Fast reader for CSMAR-like xlsx files. Keeps row 1 as variable names and skips rows 2-3."""
    rows = []
    with zipfile.ZipFile(path) as zf:
        shared = load_shared_strings(zf)
        sheet = sheet1_path(zf)
        wanted_idx = None
        context = ET.iterparse(zf.open(sheet), events=("end",))
        data_rows = 0
        for _, elem in context:
            if elem.tag != "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}row":
                continue
            r = int(elem.attrib.get("r", "0"))
            values_by_col = {}
            for cell in elem:
                if cell.tag != "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}c":
                    continue
                ref = cell.attrib.get("r", "")
                if ref:
                    values_by_col[col_to_num(ref)] = cell_value(cell, shared)
            if r == 1:
                header_map = {v: k for k, v in values_by_col.items() if v is not None}
                missing = [c for c in usecols if c not in header_map]
                if missing:
                    raise ValueError(f"{path} missing columns: {missing}")
                wanted_idx = [header_map[c] for c in usecols]
            elif r >= 4 and wanted_idx is not None:
                rows.append([values_by_col.get(i) for i in wanted_idx])
                data_rows += 1
                if progress_label and data_rows % progress_every == 0:
                    print(f"  [{progress_label}] read {data_rows:,} data rows...")
            elem.clear()
    if progress_label:
        print(f"  [{progress_label}] finished reading {len(rows):,} data rows")
    return pd.DataFrame(rows, columns=usecols)


def read_xlsx_flexible(
    path: Path,
    required_cols: list[str],
    stk_aliases: list[str] | None = None,
    date_aliases: list[str] | None = None,
    typrep_aliases: list[str] | None = None,
    optional_cols: list[str] | None = None,
    progress_label: str | None = None,
) -> tuple[pd.DataFrame, str, str, str | None]:
    """Read an xlsx with flexible key-column aliases.

    Returns (df, stk_col, date_col, typrep_col). Required business columns must
    exist. Optional business columns are included when present and otherwise
    created as missing columns.
    """
    stk_aliases = stk_aliases or ["Stkcd", "stkcd", "Symbol", "证券代码", "股票代码", "code"]
    date_aliases = date_aliases or ["Accper", "Enddate", "EndDate", "Reptdt", "Trdynt", "year", "Year", "统计截止日期", "日期"]
    typrep_aliases = typrep_aliases or ["Typrep", "typrep", "报表类型", "ReportType"]
    optional_cols = optional_cols or []

    try:
        with zipfile.ZipFile(path) as zf:
            shared = load_shared_strings(zf)
            sheet = sheet1_path(zf)
            header_values = {}
            context = ET.iterparse(zf.open(sheet), events=("end",))
            for _, elem in context:
                if elem.tag != "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}row":
                    continue
                if elem.attrib.get("r") == "1":
                    for cell in elem:
                        if cell.tag != "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}c":
                            continue
                        ref = cell.attrib.get("r", "")
                        if ref:
                            header_values[col_to_num(ref)] = cell_value(cell, shared)
                    elem.clear()
                    break
                elem.clear()
        existing = {str(v).strip(): str(v).strip() for v in header_values.values() if v is not None and str(v).strip()}
    except Exception:
        existing = {}

    # Some CSMAR xlsx files use workbook structures that the fast XML reader
    # cannot inspect reliably. Fall back to pandas for header discovery.
    if not existing:
        header_df = pd.read_excel(path, nrows=0)
        existing = {str(c).strip(): str(c).strip() for c in header_df.columns if str(c).strip()}

    def pick(aliases: list[str], label: str, required: bool = True) -> str | None:
        for alias in aliases:
            if alias in existing:
                return existing[alias]
        if required:
            raise ValueError(f"{path} missing {label}. Tried aliases: {aliases}")
        return None

    stk_col = pick(stk_aliases, "stock-code column")
    date_col = pick(date_aliases, "date/year column")
    typrep_col = pick(typrep_aliases, "report-type column", required=False)

    cols = [stk_col, date_col]
    if typrep_col:
        cols.append(typrep_col)
    missing_required = [c for c in required_cols if c not in existing]
    if missing_required:
        raise ValueError(f"{path} missing business columns: {missing_required}")
    cols.extend(required_cols)
    present_optional = [c for c in optional_cols if c in existing]
    missing_optional = [c for c in optional_cols if c not in existing]
    cols.extend(present_optional)

    # Preserve order while removing duplicates.
    cols = list(dict.fromkeys(cols))
    try:
        df = read_xlsx_selected(path, cols, progress_label=progress_label)
    except Exception:
        print(f"  [{progress_label or path.name}] fast reader failed; falling back to pandas.read_excel")
        df = pd.read_excel(path, usecols=cols, skiprows=[1, 2])
    for col in missing_optional:
        df[col] = np.nan
        print(f"  note: optional column {col} not found in {path.name}; filled with missing")
    return df, stk_col, date_col, typrep_col


def standardize_firm_year(
    df: pd.DataFrame,
    stk_col: str,
    date_col: str,
    annual_only: bool = True,
    typrep_col: str | None = None,
) -> pd.DataFrame:
    df = df.rename(columns={stk_col: "stkcd"})
    df["stkcd"] = clean_stkcd(df["stkcd"])
    df["_date"] = pd.to_datetime(df[date_col], errors="coerce")
    if annual_only:
        df = df[(df["_date"].dt.month == 12) & (df["_date"].dt.day == 31)].copy()
    df["year"] = df["_date"].dt.year
    df = df.dropna(subset=["stkcd", "year"]).copy()
    df["year"] = df["year"].astype(int)
    if typrep_col and typrep_col in df.columns:
        df["_ty_rank"] = np.where(df[typrep_col].astype(str).str.upper().eq("A"), 0, 1)
        df = df.sort_values(["stkcd", "year", "_ty_rank"]).drop_duplicates(["stkcd", "year"], keep="first")
        df = df.drop(columns=["_ty_rank"])
    else:
        df = df.drop_duplicates(["stkcd", "year"], keep="last")
    return df.drop(columns=["_date"], errors="ignore")


def to_numeric(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    for col in cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df
