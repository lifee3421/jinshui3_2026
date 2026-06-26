from pathlib import Path


# Locate the project by this file's position instead of hard-coding a Chinese path.
# _pipeline_config.py -> 01_build -> code -> new_jinshui
PROJECT = Path(__file__).resolve().parents[2]
ROOT = PROJECT.parent

RAW = PROJECT / "data" / "raw"
CSMAR = RAW / "csmar"

INTERIM = PROJECT / "data" / "interim"
PROCESSED = PROJECT / "data" / "processed"
FINAL = PROJECT / "data" / "final"
LOGS = PROJECT / "output" / "logs"

for folder in [RAW, CSMAR, INTERIM, PROCESSED, FINAL, LOGS]:
    folder.mkdir(parents=True, exist_ok=True)


def find_file(root: Path, filename: str) -> Path:
    """Find a raw file by its stable file name, ignoring CSMAR download-folder IDs."""
    matches = sorted(root.rglob(filename))
    if not matches:
        raise FileNotFoundError(f"Cannot find {filename} under {root}")
    if len(matches) > 1:
        print(f"Warning: multiple {filename} found; using {matches[0]}")
    return matches[0]


def find_by_keywords(root: Path, keywords: list[str], suffix: str = ".xlsx") -> Path:
    """Find a file when the exact Chinese file name may vary slightly."""
    candidates = []
    for path in root.rglob(f"*{suffix}"):
        name = path.name
        if all(k in name for k in keywords):
            candidates.append(path)
    candidates = sorted(candidates)
    if not candidates:
        raise FileNotFoundError(f"Cannot find file with keywords {keywords} under {root}")
    if len(candidates) > 1:
        print(f"Warning: multiple files with {keywords} found; using {candidates[0]}")
    return candidates[0]


# Keep a wide window in data construction. Cut the paper sample only in analysis.
# 2008 gives lag support for 2009/2010; 2020 gives room for post-window checks.
BUILD_START_YEAR = 2008
BUILD_END_YEAR = 2020

PAPER_START_YEAR = 2010
PAPER_END_YEAR = 2018
ABS_PRE_END_YEAR = 2015


RAW_FILES = {
    # CSMAR tables: only the inner stable xlsx names matter.
    # The outer download folders can be named "xxxx095405450..." or anything else.
    "balance": find_file(CSMAR, "FS_Combas.xlsx"),
    "income": find_file(CSMAR, "FS_Comins.xlsx"),
    "cashflow": find_file(CSMAR, "FS_Comscfd.xlsx"),
    "manager": find_file(CSMAR, "CG_ManagerShareSalary.xlsx"),
    "basic": find_file(CSMAR, "STK_LISTEDCOINFOANL.xlsx"),
    "audit": find_file(CSMAR, "AR_LISTCOMPAUDIT.xlsx"),
    "top_holder": find_file(CSMAR, "HLD_CR.xlsx"),
    "ownership": find_file(CSMAR, "EN_EquityNatureAll.xlsx"),
    "stock_return": find_file(CSMAR, "TRD_Year.xlsx"),

    # Non-CSMAR files: these are searched by keywords so names can vary a little.
    "city": find_by_keywords(RAW, ["地级市", "控制变量"]),
    "policy": find_by_keywords(RAW, ["金税三期"]),
    "lerner": find_by_keywords(RAW, ["勒纳"]),
}


OUT_FILES = {
    "firm_raw_panel": INTERIM / "01_firm_raw_panel.pkl",
    "firm_city_policy": INTERIM / "02_firm_city_policy.pkl",
    "variables_panel": PROCESSED / "03_variables_panel.dta",
    "analysis_panel": PROCESSED / "04_analysis_panel_2010_2018.dta",
    "absda_panel": PROCESSED / "05_analysis_panel_with_absda.dta",
}
