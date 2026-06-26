"""
Placeholder for full raw-to-panel rebuild.

Use this only after column mappings are confirmed. The analysis layer already
works from the checked final dta through 01_start_from_existing_final.do.

Planned rebuild order:
1. Read CSMAR tables and standardize stkcd/year.
2. Merge firm-year financial, governance, ownership, audit, and market data.
3. Merge city controls by city_code/year.
4. Merge Golden Tax III policy timing by city_code.
5. Merge Lerner index by stkcd/year.
6. Construct variables and export data/processed/analysis_panel.dta.
"""

from pathlib import Path

import pandas as pd

ROOT = Path(r"D:\经济学\jinshui\new_jinshui")
RAW = Path(r"D:\经济学\jinshui\data\raw")
OUT = ROOT / "data" / "processed" / "analysis_panel_from_raw.dta"


def standardize_firm_year(df: pd.DataFrame) -> pd.DataFrame:
    """Standardize common firm-year keys after manual column mapping."""
    if "stkcd" in df.columns:
        df["stkcd"] = df["stkcd"].astype(str).str.extract(r"(\d+)")[0].str.zfill(6)
    if "year" in df.columns:
        df["year"] = pd.to_numeric(df["year"], errors="coerce").astype("Int64")
    return df


def main() -> None:
    raise NotImplementedError(
        "Fill this file after confirming each CSMAR table's stkcd/year columns. "
        "For now, use 01_start_from_existing_final.do."
    )


if __name__ == "__main__":
    main()

