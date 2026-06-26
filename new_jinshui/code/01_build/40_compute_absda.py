from __future__ import annotations

import time
import numpy as np
import pandas as pd

from _pipeline_config import ABS_PRE_END_YEAR, OUT_FILES, PAPER_END_YEAR, PAPER_START_YEAR
from _pipeline_utils import winsor


def compute_abs_da(df: pd.DataFrame) -> pd.DataFrame:
    t0 = time.perf_counter()
    print("Preparing ABS_DA inputs...")
    df = df.sort_values(["stkcd", "year"]).copy()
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

    ind = df["IndustryCodeC"].where(df["IndustryCodeC"].notna(), df["IndustryCode"])
    df["abs_industry"] = ind.astype(str).str.strip()
    df.loc[df["abs_industry"].isin(["", "nan", "None"]), "abs_industry"] = np.nan

    needed = ["TA_A", "inv_A", "dREV_A", "PPE_A", "IA_A", "dREC", "A_lag", "abs_industry"]
    work = df.dropna(subset=needed).copy()
    work = work[work["A_lag"] > 0].copy()

    for col in ["TA_A", "inv_A", "dREV_A", "PPE_A", "IA_A", "dREC"]:
        work[col] = winsor(work[col])
    work["dREV_dREC_A"] = (work["dREV"] - work["dREC"]) / work["A_lag"]
    work = work.dropna(subset=["dREV_dREC_A"])

    work["ind_year"] = work["abs_industry"].astype(str) + "_" + work["year"].astype(str)
    work["N_obs"] = work.groupby("ind_year")["stkcd"].transform("size")
    work = work[work["N_obs"] >= 10].copy()
    print(f"  usable rows after missing/filter: {len(work):,}")
    print(f"  industry-year groups: {work['ind_year'].nunique():,}")

    work["NDA_jones"] = np.nan
    work["NDA_lu"] = np.nan

    groups = list(work.groupby("ind_year").groups.items())
    total = len(groups)
    for n, (_, idx) in enumerate(groups, start=1):
        if n == 1 or n % 25 == 0 or n == total:
            print(f"  ABS_DA regressions {n}/{total} groups...")
        sub = work.loc[idx]
        y = sub["TA_A"].to_numpy(float)

        xj = np.column_stack([np.ones(len(sub)), sub[["inv_A", "dREV_A", "PPE_A"]].to_numpy(float)])
        if len(sub) >= xj.shape[1]:
            beta = np.linalg.lstsq(xj, y, rcond=None)[0]
            xj_nda = np.column_stack([
                np.ones(len(sub)),
                sub[["inv_A"]].to_numpy(float),
                sub[["dREV_dREC_A"]].to_numpy(float),
                sub[["PPE_A"]].to_numpy(float),
            ])
            work.loc[idx, "NDA_jones"] = xj_nda @ beta

        xl = np.column_stack([np.ones(len(sub)), sub[["inv_A", "dREV_A", "PPE_A", "IA_A"]].to_numpy(float)])
        if len(sub) >= xl.shape[1]:
            beta = np.linalg.lstsq(xl, y, rcond=None)[0]
            xl_nda = np.column_stack([
                np.ones(len(sub)),
                sub[["inv_A"]].to_numpy(float),
                sub[["dREV_dREC_A"]].to_numpy(float),
                sub[["PPE_A", "IA_A"]].to_numpy(float),
            ])
            work.loc[idx, "NDA_lu"] = xl_nda @ beta

    work["DA_jones"] = work["TA_A"] - work["NDA_jones"]
    work["ABS_DA_jones"] = winsor(work["DA_jones"].abs())
    work["DA_lu"] = work["TA_A"] - work["NDA_lu"]
    work["ABS_DA_lu"] = winsor(work["DA_lu"].abs())

    abs_cols = ["stkcd", "year", "abs_industry", "N_obs", "DA_jones", "ABS_DA_jones", "DA_lu", "ABS_DA_lu"]
    print(f"  ABS_DA done in {time.perf_counter() - t0:.1f}s")
    return work[abs_cols].copy()


def add_pre_groups(abs_df: pd.DataFrame) -> pd.DataFrame:
    out = abs_df.copy()
    for model in ["jones", "lu"]:
        col = f"ABS_DA_{model}"
        firm_col = f"ABS_DA_{model}_firm"
        high_col = f"High_ABS_DA_{model}"
        low_col = f"Low_ABS_DA_{model}"
        pre = (
            out.loc[out["year"] <= ABS_PRE_END_YEAR]
            .groupby("stkcd", as_index=False)[col]
            .mean()
            .rename(columns={col: firm_col})
        )
        out = out.merge(pre, on="stkcd", how="left")
        med = out[firm_col].median(skipna=True)
        out[high_col] = np.where(out[firm_col].notna(), (out[firm_col] > med).astype(float), np.nan)
        out[low_col] = np.where(out[firm_col].notna(), (out[firm_col] <= med).astype(float), np.nan)
    return out


def main() -> None:
    t0 = time.perf_counter()
    print("Loading variables panel...")
    panel = pd.read_stata(OUT_FILES["variables_panel"], convert_categoricals=False)
    print(f"  rows={len(panel):,}, columns={len(panel.columns):,}")
    abs_df = add_pre_groups(compute_abs_da(panel))

    keep_cols = [
        "stkcd", "year", "abs_industry", "N_obs",
        "DA_jones", "ABS_DA_jones", "ABS_DA_jones_firm", "High_ABS_DA_jones", "Low_ABS_DA_jones",
        "DA_lu", "ABS_DA_lu", "ABS_DA_lu_firm", "High_ABS_DA_lu", "Low_ABS_DA_lu",
    ]
    out = panel.merge(abs_df[keep_cols], on=["stkcd", "year"], how="left")
    out = out[(out["year"] >= PAPER_START_YEAR) & (out["year"] <= PAPER_END_YEAR)].copy()
    out.to_stata(OUT_FILES["absda_panel"], write_index=False, version=118)
    print(f"Saved: {OUT_FILES['absda_panel']}")
    print(out[["ABS_DA_jones", "High_ABS_DA_jones", "ABS_DA_lu", "High_ABS_DA_lu"]].notna().sum())
    print(out.loc[out["ABS_DA_jones"].notna(), "year"].value_counts().sort_index())
    print(f"Done compute_absda in {time.perf_counter() - t0:.1f}s")


if __name__ == "__main__":
    main()
