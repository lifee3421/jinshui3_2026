"""
Template for annual-report text variables.

Input should contain at least:
    stkcd, year, text

Output:
    stkcd, year, TaxAttention, Pessimism
"""

from pathlib import Path
import re
import pandas as pd

ROOT = Path(r"D:\经济学\jinshui\new_jinshui")
INPUT = ROOT / "data" / "interim" / "annual_report_text.csv"
OUTPUT = ROOT / "data" / "processed" / "text_variables.csv"

TAX_WORDS = [
    "税务", "税收", "征管", "稽查", "发票", "金税", "纳税信用",
    "税务风险", "税务合规", "补缴税款", "税收优惠",
]

PESSIMISM_WORDS = [
    "困难", "压力", "不确定", "下滑", "减少", "恶化", "风险",
    "挑战", "疲弱", "紧张",
]


def count_words(text: str, words: list[str]) -> int:
    if not isinstance(text, str):
        return 0
    return sum(len(re.findall(re.escape(w), text)) for w in words)


def main() -> None:
    df = pd.read_csv(INPUT, encoding="utf-8-sig")
    df["text_len"] = df["text"].fillna("").str.len()
    df["tax_count"] = df["text"].apply(lambda x: count_words(x, TAX_WORDS))
    df["pess_count"] = df["text"].apply(lambda x: count_words(x, PESSIMISM_WORDS))

    # Normalize by text length. Multiply by 10,000 for readability.
    df["TaxAttention"] = df["tax_count"] / df["text_len"].replace(0, pd.NA) * 10000
    df["Pessimism"] = df["pess_count"] / df["text_len"].replace(0, pd.NA) * 10000

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    df[["stkcd", "year", "TaxAttention", "Pessimism"]].to_csv(
        OUTPUT, index=False, encoding="utf-8-sig"
    )


if __name__ == "__main__":
    main()

