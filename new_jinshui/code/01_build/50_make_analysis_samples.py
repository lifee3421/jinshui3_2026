from __future__ import annotations

import time
import pandas as pd

from _pipeline_config import OUT_FILES, PAPER_END_YEAR, PAPER_START_YEAR


CORE_VARS = [
    "stkcd", "year", "did", "Net_TC", "Occupied_Fund", "Provided_Fund",
    "SIZE", "LEV", "ROA", "GROWTH", "AGE", "BIG4",
    "Ln_Pgdp", "Fin_Dev", "Gov_Intervene", "Ind_Struct",
]

CONTROL_VARS_DIAGNOSTIC = ["MB", "TOP1", "MSALARY", "MSH"]


def main() -> None:
    t0 = time.perf_counter()
    print("Loading ABS_DA panel...")
    df = pd.read_stata(OUT_FILES["absda_panel"], convert_categoricals=False)
    print(f"  before filters: rows={len(df):,}")
    df = df[(df["year"] >= PAPER_START_YEAR) & (df["year"] <= PAPER_END_YEAR)].copy()
    print(f"  after paper-window filter: rows={len(df):,}")
    print("  missing diagnostics before final filter:")
    diag_cols = [c for c in CORE_VARS + CONTROL_VARS_DIAGNOSTIC if c in df.columns]
    print(df[diag_cols].isna().sum().sort_values(ascending=False).to_string())
    df = df.dropna(subset=[c for c in CORE_VARS if c in df.columns])
    print(f"  after core-variable nonmissing filter: rows={len(df):,}")
    df.to_stata(OUT_FILES["analysis_panel"], write_index=False, version=118)
    print(f"Saved: {OUT_FILES['analysis_panel']}")
    print(f"Rows={len(df):,}, firms={df['stkcd'].nunique():,}, years={df['year'].min()}-{df['year'].max()}")
    print(f"Done make_analysis_samples in {time.perf_counter() - t0:.1f}s")


if __name__ == "__main__":
    main()
