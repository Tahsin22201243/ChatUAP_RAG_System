"""Build the knowledge base (data/knowledge.json) from the Excel dataset.

The Excel sheet has one row per test case:
    ID | English Query | Bengali Query | Banglish Query | Expected Answer (Ground Truth) | ...

We keep only the question variants and the ground-truth answer, and remove exact
duplicates (the sheet repeats each question ~2x).
"""
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
XLSX_PATH = BASE_DIR / "data" / "RAG_Defence.xlsx"
KB_PATH = BASE_DIR / "data" / "knowledge.json"

ANSWER_COL = "Expected Answer (Ground Truth)"
QUERY_COLS = {"en": "English Query", "bn": "Bengali Query", "bl": "Banglish Query"}


def build_kb(xlsx_path=XLSX_PATH, out_path=KB_PATH):
    import pandas as pd  # only needed here, keeps the deployed bundle small

    # header=1 because row 0 is the title "Test Dataset 5125"
    df = pd.read_excel(xlsx_path, sheet_name=0, header=1)
    df.columns = [str(c).strip() for c in df.columns]
    df = df.dropna(subset=[ANSWER_COL])

    entries, seen = [], set()
    for _, row in df.iterrows():
        item = {"id": int(row["ID"])}
        for key, col in QUERY_COLS.items():
            val = row.get(col)
            item[key] = "" if pd.isna(val) else str(val).strip()
        item["answer"] = str(row[ANSWER_COL]).strip()

        # skip exact duplicates (same 3 questions + same answer)
        sig = (item["en"], item["bn"], item["bl"], item["answer"])
        if sig in seen:
            continue
        seen.add(sig)
        entries.append(item)

    Path(out_path).write_text(
        json.dumps(entries, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    return len(df), len(entries)


if __name__ == "__main__":
    rows, kept = build_kb()
    print(f"{rows} rows read -> {kept} unique Q&A entries saved to {KB_PATH}")
