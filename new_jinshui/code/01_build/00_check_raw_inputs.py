"""
Check whether the expected raw inputs can be found.

The paths come from _pipeline_config.py, which searches CSMAR files by stable
inner file names such as FS_Combas.xlsx and TRD_Year.xlsx.
"""

from __future__ import annotations


def main() -> None:
    try:
        from _pipeline_config import RAW, CSMAR, RAW_FILES
    except FileNotFoundError as exc:
        print("Raw input check failed.")
        print(exc)
        print("\nExpected layout:")
        print("new_jinshui/data/raw/")
        print("  raw_dzx_金税三期实施.xlsx")
        print("  raw_地级市控制变量（最终结果）.xlsx")
        print("  上市公司赫芬达尔指数、企业勒纳指数（1999-2024年）.xlsx")
        print("  csmar/")
        print("    .../FS_Combas.xlsx")
        print("    .../FS_Comins.xlsx")
        print("    .../FS_Comscfd.xlsx")
        print("    .../TRD_Year.xlsx")
        raise SystemExit(1)

    print(f"RAW   = {RAW}")
    print(f"CSMAR = {CSMAR}\n")

    missing = []
    for name, path in RAW_FILES.items():
        ok = path.exists()
        print(f"{name:14s} {'OK' if ok else 'MISSING'}  {path}")
        if not ok:
            missing.append(name)

    if missing:
        raise SystemExit(f"\nMissing raw inputs: {', '.join(missing)}")

    print("\nAll expected raw inputs are present.")


if __name__ == "__main__":
    main()
