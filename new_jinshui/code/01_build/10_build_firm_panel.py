from __future__ import annotations

import time
import pandas as pd

from _pipeline_config import BUILD_END_YEAR, BUILD_START_YEAR, OUT_FILES, RAW_FILES
from _pipeline_utils import progress_line, read_xlsx_flexible, standardize_firm_year, to_numeric


TABLES = {
    "balance": {
        "path": RAW_FILES["balance"],
        "required": [
            "A001000000", "A001111000", "A001112000", "A001212000",
            "A002000000", "A002108000", "A002113000", "A003100000",
        ],
        "optional": ["A001218000", "A001223000", "A002107000", "A002109000", "A002128000", "A003101000"],
    },
    "income": {
        "path": RAW_FILES["income"],
        "required": ["B001101000", "B002000000"],
        "optional": ["B001000000", "B002100000"],
    },
    "cashflow": {
        "path": RAW_FILES["cashflow"],
        "required": ["C001000000"],
        "optional": ["C001021000"],
    },
    "manager": {
        "path": RAW_FILES["manager"],
        "required": [],
        "optional": ["Top3ManageSumSalary", "ManageHoldshares"],
    },
    "basic": {
        "path": RAW_FILES["basic"],
        "required": [],
        "optional": [
            "ShortName", "IndustryName", "IndustryCode", "IndustryNameC", "IndustryCodeC",
            "EstablishDate", "CITYCODE", "CITY", "PROVINCE", "LISTINGSTATE",
        ],
    },
    "audit": {
        "path": RAW_FILES["audit"],
        "required": [],
        "optional": ["AccountingFirmName"],
    },
    "top_holder": {
        "path": RAW_FILES["top_holder"],
        "required": [],
        "optional": ["LargestHolderRate", "Shrcr1"],
    },
    "ownership": {
        "path": RAW_FILES["ownership"],
        "required": [],
        "optional": ["EquityNatureID", "EquityNature"],
    },
    "stock_return": {
        "path": RAW_FILES["stock_return"],
        "required": [],
        "optional": ["Ysmvttl"],
    },
}


def read_table(name: str, spec: dict) -> pd.DataFrame:
    t0 = time.perf_counter()
    print(f"Reading {name}: {spec['path']}")
    df, stk_col, date_col, typrep_col = read_xlsx_flexible(
        spec["path"],
        required_cols=spec.get("required", []),
        optional_cols=spec.get("optional", []),
        progress_label=name,
    )
    df = standardize_firm_year(df, stk_col, date_col, annual_only=True, typrep_col=typrep_col)
    df = df[(df["year"] >= BUILD_START_YEAR) & (df["year"] <= BUILD_END_YEAR)].copy()

    non_numeric = {"stkcd", "year", stk_col, date_col, typrep_col, "ShortName", "IndustryName", "IndustryCode", "IndustryNameC", "IndustryCodeC",
                   "EstablishDate", "CITY", "PROVINCE", "LISTINGSTATE", "AccountingFirmName", "EquityNature"}
    numeric_cols = [c for c in df.columns if c not in non_numeric]
    df = to_numeric(df, numeric_cols)
    print(f"  key columns: stk={stk_col}, date={date_col}, typrep={typrep_col}")
    print(f"  rows={len(df):,}, years={df['year'].min()}-{df['year'].max()}")
    print(f"  done {name} in {time.perf_counter() - t0:.1f}s")
    return df


def main() -> None:
    total_start = time.perf_counter()
    frames = []
    total = len(TABLES)
    print(f"Firm-panel build has {total} source tables.")
    for idx, (name, spec) in enumerate(TABLES.items(), start=1):
        print(f"\n[{idx}/{total}]")
        frames.append(read_table(name, spec))
        progress_line("read source tables", idx, total, total_start)

    print("\nMerging firm-level tables...")
    merge_start = time.perf_counter()
    panel = frames[0]
    merge_total = len(frames) - 1
    for merge_idx, df in enumerate(frames[1:], start=1):
        table_no = merge_idx + 1
        print(f"  merging table {table_no}/{len(frames)}: left rows={len(panel):,}, right rows={len(df):,}")
        panel = panel.merge(df, on=["stkcd", "year"], how="outer", suffixes=("", f"_src{table_no}"))
        progress_line("merge firm tables", merge_idx, merge_total, merge_start)
    print(f"  merge done in {time.perf_counter() - merge_start:.1f}s")

    panel = panel.sort_values(["stkcd", "year"]).reset_index(drop=True)
    panel.to_pickle(OUT_FILES["firm_raw_panel"])
    print(f"Saved: {OUT_FILES['firm_raw_panel']}")
    print(f"Rows={len(panel):,}, columns={len(panel.columns):,}, years={panel['year'].min()}-{panel['year'].max()}")
    print(f"Total time: {time.perf_counter() - total_start:.1f}s")


if __name__ == "__main__":
    main()
