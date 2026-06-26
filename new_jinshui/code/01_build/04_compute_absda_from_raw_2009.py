"""
Compute ABS_DA using raw CSMAR financial data with 2009 as lag support.

This script does not rebuild the full paper panel. It only:
1. reads the financial fields needed for Modified Jones / Lu extension models;
2. appends 2009 lag support to the existing checked panel;
3. computes yearly ABS_DA for 2010-2018;
4. creates pre-policy firm-level groups using year <= 2015;
5. saves a new dta with ABS_DA merged back.

Input panel:
    D:/经济学/jinshui/data/final/无敌的dta.dta

Output:
    D:/经济学/jinshui/new_jinshui/data/processed/analysis_panel_with_raw2009_absda.dta
"""

from __future__ import annotations

from pathlib import Path
import re
import zipfile
import xml.etree.ElementTree as ET

import numpy as np
import pandas as pd


ROOT = Path(r"D:\经济学\jinshui")
NEW = ROOT / "new_jinshui"
RAW = ROOT / "data" / "raw" / "csmar"
OLD_PANEL = ROOT / "data" / "final" / "无敌的dta.dta"
OUT = NEW / "data" / "processed" / "analysis_panel_with_raw2009_absda.dta"
REPORT = NEW / "output" / "logs" / "absda_raw2009_report.txt"

BALANCE = RAW / "资产负债表201241326(仅供中央财经大学使用)" / "FS_Combas.xlsx"
INCOME = RAW / "利润表201701281(仅供中央财经大学使用)" / "FS_Comins.xlsx"
CASHFLOW = RAW / "现金流量表(直接法)201924173(仅供中央财经大学使用)" / "FS_Comscfd.xlsx"
INFO = RAW / "上市公司基本信息年度表203047972(仅供中央财经大学使用)" / "STK_LISTEDCOINFOANL.xlsx"

YEAR_MIN = 2010
YEAR_MAX = 2018
LAG_SUPPORT_YEAR = 2009
ABS_PRE_END = 2015


def clean_stkcd(s: pd.Series) -> pd.Series:
    return (
        s.astype(str)
        .str.extract(r"(\d+)", expand=False)
        .str.zfill(6)
    )


def winsor(s: pd.Series, lower: float = 0.01, upper: float = 0.99) -> pd.Series:
    x = pd.to_numeric(s, errors="coerce")
    lo = x.quantile(lower)
    hi = x.quantile(upper)
    return x.clip(lo, hi)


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
        texts = [t.text or "" for t in si.findall(".//a:t", ns)]
        strings.append("".join(texts))
    return strings


def sheet1_path(zf: zipfile.ZipFile) -> str:
    if "xl/worksheets/sheet1.xml" in zf.namelist():
        return "xl/worksheets/sheet1.xml"
    candidates = [n for n in zf.namelist() if n.startswith("xl/worksheets/sheet") and n.endswith(".xml")]
    if not candidates:
        raise ValueError("No worksheet XML found")
    return sorted(candidates)[0]


def cell_value(cell: ET.Element, shared: list[str]) -> object:
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    cell_type = cell.attrib.get("t")
    if cell_type == "inlineStr":
        texts = [t.text or "" for t in cell.findall(f".//{ns}t")]
        return "".join(texts)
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


def read_csmar_excel(path: Path, usecols: list[str], date_col: str) -> pd.DataFrame:
    rows = []
    with zipfile.ZipFile(path) as zf:
        shared = load_shared_strings(zf)
        sheet = sheet1_path(zf)
        wanted_idx = None
        context = ET.iterparse(zf.open(sheet), events=("end",))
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
            elem.clear()
    df = pd.DataFrame(rows, columns=usecols)
    df = df.rename(columns={"Stkcd": "stkcd", "Symbol": "stkcd"})
    df["stkcd"] = clean_stkcd(df["stkcd"])
    df["_date"] = pd.to_datetime(df[date_col], errors="coerce")
    # CSMAR financial exports may include quarterly rows and a Jan-01 row that
    # repeats the previous fiscal-year report. Keep fiscal year-end annual rows.
    df = df[(df["_date"].dt.month == 12) & (df["_date"].dt.day == 31)].copy()
    df["year"] = df["_date"].dt.year
    df = df.dropna(subset=["stkcd", "year"])
    df["year"] = df["year"].astype(int)
    if "Typrep" in df.columns:
        # Prefer consolidated statements when duplicated. If a firm-year only has
        # one statement type, keep it.
        df["_ty_rank"] = np.where(df["Typrep"].astype(str).str.upper().eq("A"), 0, 1)
        df = df.sort_values(["stkcd", "year", "_ty_rank"]).drop_duplicates(["stkcd", "year"])
        df = df.drop(columns=["_ty_rank"])
    else:
        df = df.drop_duplicates(["stkcd", "year"])
    return df


def load_abs_inputs() -> pd.DataFrame:
    bal_cols = [
        "Stkcd", "Accper", "Typrep",
        "A001000000", "A001111000", "A001212000", "A001218000", "A001223000",
    ]
    inc_cols = ["Stkcd", "Accper", "Typrep", "B001101000", "B002000000"]
    cf_cols = ["Stkcd", "Accper", "Typrep", "C001000000"]
    info_cols = ["Symbol", "EndDate", "IndustryCode", "IndustryCodeC"]

    bal = read_csmar_excel(BALANCE, bal_cols, "Accper")
    inc = read_csmar_excel(INCOME, inc_cols, "Accper")
    cf = read_csmar_excel(CASHFLOW, cf_cols, "Accper")
    info = read_csmar_excel(INFO, info_cols, "EndDate")

    # 2009 is needed only as lag support, so industry is needed for 2010-2018.
    info = info[["stkcd", "year", "IndustryCode", "IndustryCodeC"]]

    df = bal.merge(inc, on=["stkcd", "year"], how="outer", suffixes=("", "_inc"))
    df = df.merge(cf, on=["stkcd", "year"], how="outer", suffixes=("", "_cf"))
    df = df.merge(info, on=["stkcd", "year"], how="left")
    df = df[(df["year"] >= LAG_SUPPORT_YEAR) & (df["year"] <= YEAR_MAX)].copy()

    numeric_cols = [
        "A001000000", "A001111000", "A001212000", "A001218000", "A001223000",
        "B001101000", "B002000000", "C001000000",
    ]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    return df


def add_industry_for_abs(df: pd.DataFrame) -> pd.DataFrame:
    # Use CSRC broad industry. For manufacturing, IndustryCodeC is already a
    # two-digit subclass in this CSMAR table; otherwise IndustryCode is enough.
    ind = df["IndustryCodeC"].where(df["IndustryCodeC"].notna(), df["IndustryCode"])
    df["abs_industry"] = ind.astype(str).str.strip()
    df.loc[df["abs_industry"].isin(["", "nan", "None"]), "abs_industry"] = np.nan
    return df


def compute_abs_da(fin: pd.DataFrame) -> pd.DataFrame:
    df = fin.sort_values(["stkcd", "year"]).copy()
    df = add_industry_for_abs(df)

    g = df.groupby("stkcd", sort=False)
    df["TA"] = df["B002000000"] - df["C001000000"]
    df["A_lag"] = g["A001000000"].shift(1)
    df["dREV"] = df["B001101000"] - g["B001101000"].shift(1)
    df["dREC"] = df["A001111000"] - g["A001111000"].shift(1)
    df["PPE"] = df["A001212000"]
    df["IA"] = df["A001218000"].fillna(0) + df["A001223000"].fillna(0)

    df["TA_A"] = df["TA"] / df["A_lag"]
    df["inv_A"] = 1 / df["A_lag"]
    df["dREV_A"] = df["dREV"] / df["A_lag"]
    df["PPE_A"] = df["PPE"] / df["A_lag"]
    df["IA_A"] = df["IA"] / df["A_lag"]

    needed = ["TA_A", "inv_A", "dREV_A", "PPE_A", "IA_A", "dREC", "A_lag", "abs_industry"]
    work = df.dropna(subset=needed).copy()
    work = work[work["A_lag"] > 0].copy()

    for col in ["TA_A", "inv_A", "dREV_A", "PPE_A", "IA_A", "dREC"]:
        work[col] = winsor(work[col])
    work["dREV_dREC_A"] = (work["dREV"] - work["dREC"]) / work["A_lag"]
    work = work.dropna(subset=["dREV_dREC_A"])

    work["NDA_jones"] = np.nan
    work["NDA_lu"] = np.nan
    work["ind_year"] = work["abs_industry"].astype(str) + "_" + work["year"].astype(str)
    work["N_obs"] = work.groupby("ind_year")["stkcd"].transform("size")
    work = work[work["N_obs"] >= 10].copy()

    for _, idx in work.groupby("ind_year").groups.items():
        sub = work.loc[idx]
        y = sub["TA_A"].to_numpy(float)

        xj = sub[["inv_A", "dREV_A", "PPE_A"]].to_numpy(float)
        xj = np.column_stack([np.ones(len(sub)), xj])
        if len(sub) >= xj.shape[1]:
            try:
                beta = np.linalg.lstsq(xj, y, rcond=None)[0]
                xj_nda = np.column_stack([
                    np.ones(len(sub)),
                    sub[["inv_A"]].to_numpy(float),
                    sub[["dREV_dREC_A"]].to_numpy(float),
                    sub[["PPE_A"]].to_numpy(float),
                ])
                work.loc[idx, "NDA_jones"] = xj_nda @ beta
            except np.linalg.LinAlgError:
                pass

        xl = sub[["inv_A", "dREV_A", "PPE_A", "IA_A"]].to_numpy(float)
        xl = np.column_stack([np.ones(len(sub)), xl])
        if len(sub) >= xl.shape[1]:
            try:
                beta = np.linalg.lstsq(xl, y, rcond=None)[0]
                xl_nda = np.column_stack([
                    np.ones(len(sub)),
                    sub[["inv_A"]].to_numpy(float),
                    sub[["dREV_dREC_A"]].to_numpy(float),
                    sub[["PPE_A", "IA_A"]].to_numpy(float),
                ])
                work.loc[idx, "NDA_lu"] = xl_nda @ beta
            except np.linalg.LinAlgError:
                pass

    work["DA_jones"] = work["TA_A"] - work["NDA_jones"]
    work["ABS_DA_jones"] = work["DA_jones"].abs()
    work["DA_lu"] = work["TA_A"] - work["NDA_lu"]
    work["ABS_DA_lu"] = work["DA_lu"].abs()

    for col in ["ABS_DA_jones", "ABS_DA_lu"]:
        work[col] = winsor(work[col])

    out = work[
        [
            "stkcd", "year", "abs_industry", "N_obs",
            "DA_jones", "ABS_DA_jones", "DA_lu", "ABS_DA_lu",
        ]
    ].copy()
    out = out[(out["year"] >= YEAR_MIN) & (out["year"] <= YEAR_MAX)].copy()
    return out


def add_pre_groups(abs_df: pd.DataFrame) -> pd.DataFrame:
    df = abs_df.copy()
    for model in ["jones", "lu"]:
        col = f"ABS_DA_{model}"
        firm_col = f"ABS_DA_{model}_firm"
        high_col = f"High_ABS_DA_{model}"
        low_col = f"Low_ABS_DA_{model}"

        pre = (
            df.loc[df["year"] <= ABS_PRE_END]
            .groupby("stkcd", as_index=False)[col]
            .mean()
            .rename(columns={col: firm_col})
        )
        df = df.merge(pre, on="stkcd", how="left")
        med = df[firm_col].median(skipna=True)
        df[high_col] = np.where(df[firm_col].notna(), (df[firm_col] > med).astype(float), np.nan)
        df[low_col] = np.where(df[firm_col].notna(), (df[firm_col] <= med).astype(float), np.nan)
    return df


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.parent.mkdir(parents=True, exist_ok=True)

    panel = pd.read_stata(OLD_PANEL, convert_categoricals=False)
    panel["stkcd"] = clean_stkcd(panel["stkcd"])
    panel["year"] = pd.to_numeric(panel["year"], errors="coerce").astype(int)

    fin = load_abs_inputs()
    abs_df = compute_abs_da(fin)
    abs_df = add_pre_groups(abs_df)

    abs_cols = [
        "stkcd", "year", "abs_industry", "N_obs",
        "DA_jones", "ABS_DA_jones", "ABS_DA_jones_firm", "High_ABS_DA_jones", "Low_ABS_DA_jones",
        "DA_lu", "ABS_DA_lu", "ABS_DA_lu_firm", "High_ABS_DA_lu", "Low_ABS_DA_lu",
    ]
    merged = panel.merge(abs_df[abs_cols], on=["stkcd", "year"], how="left")
    merged.to_stata(OUT, write_index=False, version=118)

    lines = [
        "ABS_DA raw-2009 computation report",
        f"input panel rows: {len(panel):,}",
        f"raw financial rows used: {len(fin):,}",
        f"ABS_DA rows computed 2010-2018: {len(abs_df):,}",
        f"merged panel rows: {len(merged):,}",
        "",
        "Non-missing counts in merged panel:",
        str(merged[["ABS_DA_jones", "ABS_DA_lu", "High_ABS_DA_jones", "High_ABS_DA_lu"]].notna().sum()),
        "",
        "Year coverage of ABS_DA_jones:",
        str(merged.loc[merged["ABS_DA_jones"].notna(), "year"].value_counts().sort_index()),
        "",
        "Output:",
        str(OUT),
    ]
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
