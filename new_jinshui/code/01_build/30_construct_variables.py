from __future__ import annotations

import time
import numpy as np
import pandas as pd

from _pipeline_config import OUT_FILES
from _pipeline_utils import winsor


def first_existing(df: pd.DataFrame, names: list[str]) -> str | None:
    for name in names:
        if name in df.columns:
            return name
    return None


def drop_with_report(df: pd.DataFrame, mask: pd.Series, reason: str) -> pd.DataFrame:
    before = len(df)
    out = df.loc[~mask.fillna(False)].copy()
    print(f"  drop {before - len(out):,} rows: {reason}")
    return out


def main() -> None:
    t0 = time.perf_counter()
    print("Loading firm-city-policy panel...")
    df = pd.read_pickle(OUT_FILES["firm_city_policy"])
    df = df.sort_values(["stkcd", "year"]).reset_index(drop=True)
    print(f"  rows={len(df):,}, columns={len(df.columns):,}")

    print("Converting numeric columns...")
    numeric_cols = [
        "A001000000", "A002000000", "A002108000", "A002109000", "A002113000", "A002128000",
        "A001111000", "A001112000", "A001212000", "A001218000", "A001223000",
        "B001101000", "B001000000", "B002000000", "B002100000", "C001000000", "C001021000",
        "A003100000", "A003101000", "Ysmvttl", "LargestHolderRate", "Shrcr1", "Top3ManageSumSalary", "ManageHoldshares",
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    print("Dropping logically invalid observations...")
    df = drop_with_report(df, df["A001000000"] <= 0, "total assets <= 0")
    df = drop_with_report(df, df["A002000000"] < 0, "total liabilities < 0")
    df = drop_with_report(df, df["A002000000"] > df["A001000000"], "total liabilities > total assets")
    df = drop_with_report(df, df["A001212000"] > df["A001000000"], "net fixed assets > total assets")

    if "IndustryCode" in df.columns:
        industry = df["IndustryCode"].astype(str).str.strip().str.upper()
        df = drop_with_report(df, industry.str.startswith(("J", "K")), "financial and real-estate industries")

    if "ShortName" in df.columns:
        short_name = df["ShortName"].astype(str)
        st_mask = short_name.str.contains(r"\*ST|ST|ＳＴ", case=False, regex=True, na=False)
        df = drop_with_report(df, st_mask, "ST and *ST firms")

    print("Constructing commercial-credit variables...")
    assets = df["A001000000"]
    df["Net_TC"] = (df["A002108000"].fillna(0) + df["A002113000"].fillna(0) - df["A001111000"].fillna(0) - df["A001112000"].fillna(0)) / assets
    df["Occupied_Fund"] = (df["A002108000"].fillna(0) + df["A002113000"].fillna(0)) / assets
    df["Provided_Fund"] = (df["A001111000"].fillna(0) + df["A001112000"].fillna(0)) / assets

    df["CFO_Ratio"] = df["C001000000"] / assets
    df["CASH"] = df["CFO_Ratio"]
    df["Tax_Burden"] = df["B002100000"] / df["B001000000"]
    df["Tax_Arrears"] = df["A002113000"] / assets

    print("Constructing firm controls...")
    df["SIZE"] = np.log(assets)
    df["LEV"] = df["A002000000"] / assets
    df["ROA"] = df["B002000000"] / assets
    df["TURN"] = df["B001101000"] / assets

    df["revenue_lag"] = df.groupby("stkcd")["B001101000"].shift(1)
    df["GROWTH"] = (df["B001101000"] - df["revenue_lag"]) / df["revenue_lag"]

    if "Ysmvttl" in df.columns:
        df["total_mkt_value_yuan"] = df["Ysmvttl"] * 1000
        df["MB"] = df["A003100000"] / df["total_mkt_value_yuan"]
    else:
        df["MB"] = np.nan

    if "EstablishDate" in df.columns:
        establish_year = pd.to_datetime(df["EstablishDate"], errors="coerce").dt.year
        df["AGE"] = np.log(df["year"] - establish_year + 1)

    if "LargestHolderRate" in df.columns and df["LargestHolderRate"].notna().any():
        df["TOP1"] = df["LargestHolderRate"]
    elif "Shrcr1" in df.columns:
        df["TOP1"] = df["Shrcr1"]
    else:
        df["TOP1"] = np.nan
    df["MSALARY"] = np.log(df["Top3ManageSumSalary"] + 1) if "Top3ManageSumSalary" in df.columns else np.nan
    df["MSH"] = np.log(df["ManageHoldshares"] + 1) if "ManageHoldshares" in df.columns else np.nan

    df["SOE"] = np.nan
    if "EquityNatureID" in df.columns:
        nature = df["EquityNatureID"].astype(str)
        df.loc[nature.eq("1") | nature.eq("1.0"), "SOE"] = 1
        df.loc[nature.isin(["2", "2.0", "3", "3.0", "4", "4.0"]), "SOE"] = 0

    df["BIG4"] = 0
    if "AccountingFirmName" in df.columns:
        df.loc[df["AccountingFirmName"].astype(str).str.contains("普华永道|德勤|毕马威|安永", na=False), "BIG4"] = 1

    print("Constructing macro variables...")
    macro_map = {
        "Fiscal_Pressure": ["财政压力", "财政收支压力"],
        "Ln_Pgdp": ["经济发展水平", "Ln_Pgdp"],
        "Fin_Dev": ["金融发展水平", "Fin_Dev"],
        "Gov_Intervene": ["政府干预程度", "Gov_Intervene"],
        "Ind_Struct": ["产业结构", "Ind_Struct"],
    }
    for new, candidates in macro_map.items():
        col = first_existing(df, candidates)
        df[new] = pd.to_numeric(df[col], errors="coerce") if col else np.nan

    if "一般公共预算支出万元" in df.columns and "一般公共预算收入万元" in df.columns and "地区生产总值万元" in df.columns:
        df["Fiscal_Pressure_Self"] = (df["一般公共预算支出万元"] - df["一般公共预算收入万元"]) / df["地区生产总值万元"]

    if "企业勒纳指数" in df.columns:
        df["Lerner"] = pd.to_numeric(df["企业勒纳指数"], errors="coerce")
    elif "Lerner" not in df.columns:
        df["Lerner"] = np.nan

    print("Winsorizing variables...")
    winsor_vars = [
        "Net_TC", "Occupied_Fund", "Provided_Fund", "CFO_Ratio", "CASH", "Tax_Burden", "Tax_Arrears",
        "SIZE", "LEV", "ROA", "TURN", "GROWTH", "MB", "AGE", "TOP1", "MSALARY", "MSH",
        "Fiscal_Pressure", "Fiscal_Pressure_Self", "Ln_Pgdp", "Fin_Dev", "Gov_Intervene", "Ind_Struct", "Lerner",
    ]
    for col in winsor_vars:
        if col in df.columns:
            df[col] = winsor(df[col])

    keep_cols = [
        # identifiers and policy variables
        "stkcd", "year", "ShortName", "IndustryCode", "IndustryCodeC", "city_code", "CITY", "PROVINCE",
        "time", "treated", "t", "did", "u",

        # raw fields needed by later ABS_DA / robustness construction
        "A001000000", "A001111000", "A001112000", "A001212000", "A001218000", "A001223000",
        "A002000000", "A002107000", "A002108000", "A002109000", "A002113000", "A002128000",
        "A003100000", "A003101000", "B001000000", "B001101000", "B002000000", "B002100000",
        "C001000000", "C001021000", "Ysmvttl", "Shrcr1",

        # constructed dependent variables, mechanisms, controls, heterogeneity variables
        "Net_TC", "Occupied_Fund", "Provided_Fund", "CFO_Ratio", "CASH", "Tax_Burden", "Tax_Arrears",
        "SIZE", "LEV", "ROA", "TURN", "GROWTH", "MB", "AGE", "TOP1", "MSALARY", "MSH", "SOE", "BIG4",
        "Fiscal_Pressure", "Fiscal_Pressure_Self", "Ln_Pgdp", "Fin_Dev", "Gov_Intervene", "Ind_Struct",
        "Lerner",
    ]
    keep_cols = [c for c in keep_cols if c in df.columns]
    df_out = df[keep_cols].copy()

    # Pandas/Stata dislike object columns that are entirely missing. Convert the
    # few kept text columns explicitly and leave numeric columns numeric.
    for col in ["stkcd", "ShortName", "IndustryCode", "IndustryCodeC", "city_code", "CITY", "PROVINCE"]:
        if col in df_out.columns:
            df_out[col] = df_out[col].where(df_out[col].notna(), "").astype(str)

    df_out.to_stata(OUT_FILES["variables_panel"], write_index=False, version=118)
    print(f"Saved: {OUT_FILES['variables_panel']}")
    print(f"Rows={len(df_out):,}, columns={len(df_out.columns):,}, years={df_out['year'].min()}-{df_out['year'].max()}")
    print(f"Done construct_variables in {time.perf_counter() - t0:.1f}s")


if __name__ == "__main__":
    main()
