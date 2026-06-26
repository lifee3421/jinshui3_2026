from __future__ import annotations

import time
import pandas as pd

from _pipeline_config import BUILD_END_YEAR, BUILD_START_YEAR, OUT_FILES, RAW_FILES
from _pipeline_utils import progress_line, standardize_city_code


def find_col(df: pd.DataFrame, candidates: list[str]) -> str:
    normalized = {str(c).strip(): c for c in df.columns}
    for c in candidates:
        if c in normalized:
            return normalized[c]
    raise KeyError(f"Could not find any of {candidates}. Existing columns: {list(df.columns)}")


def load_city_controls() -> pd.DataFrame:
    city = pd.read_excel(RAW_FILES["city"])
    year_col = find_col(city, ["year", "年份", "Year"])
    code_col = find_col(city, ["city_code", "citycd", "城市代码", "地级市代码", "CITYCODE"])
    city = city.rename(columns={year_col: "year", code_col: "city_code"})
    city["year"] = pd.to_numeric(city["year"], errors="coerce")
    city["city_code"] = standardize_city_code(city["city_code"])
    city = city.dropna(subset=["year", "city_code"]).copy()
    city["year"] = city["year"].astype(int)
    city = city[(city["year"] >= BUILD_START_YEAR) & (city["year"] <= BUILD_END_YEAR)]
    city = city.drop_duplicates(["city_code", "year"])
    return city


def load_policy() -> pd.DataFrame:
    policy = pd.read_excel(RAW_FILES["policy"])
    code_col = find_col(policy, ["city_code", "城市代码", "地级市代码", "区划代码", "CITYCODE"])
    policy = policy.rename(columns={code_col: "city_code"})
    policy["city_code"] = standardize_city_code(policy["city_code"])
    policy["time"] = pd.to_numeric(policy["time"], errors="coerce")
    if "treated" not in policy.columns:
        policy["treated"] = policy["time"].notna().astype(int)
    policy["treated"] = pd.to_numeric(policy["treated"], errors="coerce").fillna(0)
    keep = [c for c in ["city_code", "time", "treated", "省份", "地级市"] if c in policy.columns]
    policy = policy[keep].dropna(subset=["city_code"]).drop_duplicates(["city_code"])
    return policy


def load_lerner() -> pd.DataFrame:
    try:
        lerner = pd.read_excel(RAW_FILES["lerner"])
    except Exception:
        return pd.DataFrame(columns=["stkcd", "year"])
    stk_col = find_col(lerner, ["stkcd", "Stkcd", "Symbol", "证券代码", "股票代码"])
    year_col = find_col(lerner, ["year", "Year", "年份", "统计年份"])
    lerner = lerner.rename(columns={stk_col: "stkcd", year_col: "year"})
    lerner["stkcd"] = lerner["stkcd"].astype(str).str.extract(r"(\d+)", expand=False).str.zfill(6)
    lerner["year"] = pd.to_numeric(lerner["year"], errors="coerce").astype("Int64")
    lerner = lerner.dropna(subset=["stkcd", "year"]).copy()
    lerner["year"] = lerner["year"].astype(int)
    lerner = lerner[(lerner["year"] >= BUILD_START_YEAR) & (lerner["year"] <= BUILD_END_YEAR)]
    return lerner.drop_duplicates(["stkcd", "year"])


def main() -> None:
    t0 = time.perf_counter()
    print("Loading firm panel...")
    firm = pd.read_pickle(OUT_FILES["firm_raw_panel"])

    if "CITYCODE" in firm.columns:
        firm["city_code"] = standardize_city_code(firm["CITYCODE"])
    elif "city_code" in firm.columns:
        firm["city_code"] = standardize_city_code(firm["city_code"])
    else:
        raise KeyError("Firm panel has no CITYCODE/city_code")

    print("Loading city controls...")
    city = load_city_controls()
    print(f"  city rows={len(city):,}")
    print("Loading policy...")
    policy = load_policy()
    print(f"  policy rows={len(policy):,}")
    print("Loading Lerner...")
    lerner = load_lerner()
    print(f"  lerner rows={len(lerner):,}")

    merge_start = time.perf_counter()
    print("Merging city controls...")
    out = firm.merge(city, on=["city_code", "year"], how="left", suffixes=("", "_city"))
    progress_line("merge city/policy/lerner", 1, 3, merge_start)
    print("Merging policy...")
    out = out.merge(policy, on="city_code", how="left", suffixes=("", "_policy"))
    progress_line("merge city/policy/lerner", 2, 3, merge_start)
    print("Merging Lerner...")
    out = out.merge(lerner, on=["stkcd", "year"], how="left", suffixes=("", "_lerner"))
    progress_line("merge city/policy/lerner", 3, 3, merge_start)

    out["t"] = (out["year"] >= out["time"]).astype(int)
    out.loc[out["time"].isna(), "t"] = 0
    out["treated"] = pd.to_numeric(out["treated"], errors="coerce").fillna(0)
    out["did"] = out["treated"] * out["t"]
    out["u"] = out["time"].notna().astype(int)

    out.to_pickle(OUT_FILES["firm_city_policy"])
    print(f"Saved: {OUT_FILES['firm_city_policy']}")
    print(f"Rows={len(out):,}, columns={len(out.columns):,}")
    if "财政压力" in out.columns:
        print("Macro match nonmissing 财政压力:", out["财政压力"].notna().mean())
    print("Policy time coverage:")
    print(out["time"].value_counts(dropna=False).sort_index())
    print(f"Done merge_city_policy in {time.perf_counter() - t0:.1f}s")


if __name__ == "__main__":
    main()
