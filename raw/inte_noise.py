#!/usr/bin/env python3
"""
add_generated_cols_and_show_diff.py
-----------------------------------
Usage:
    python add_generated_cols_and_show_diff.py results.jsonl it2_nonNR_tc_filtered.tsv

결과:
    • TSV에 new_next_turn_query, new_rewrited_query 두 컬럼 추가
    • 파일명*_gen.tsv 로 저장
    • 콘솔에 행별 원본 vs. 생성값 비교 출력
"""

from pathlib import Path
import sys
import json
import pandas as pd

# JSONL 에서 읽어올 키 → TSV 에 추가할 새 컬럼명
KEY_TO_COL = {
    "new_query": "noise_query",    
}

def load_jsonl(path: Path):
    with path.open("r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]

def main(jsonl_path: Path, tsv_path: Path) -> None:
    # ---------- 1) generated JSONL ----------
    records = load_jsonl(jsonl_path)

    # ---------- 2) 원본 TSV ----------
    df = pd.read_csv(tsv_path, sep="\t", dtype=str).fillna("")

    if len(df) != len(records):
        raise ValueError(f"Row mismatch: TSV {len(df)} ≠ JSONL {len(records)}")

    # ---------- 3) 새 컬럼 생성 ----------
    for key, new_col in KEY_TO_COL.items():
        df[new_col] = [r.get(key, "") for r in records]

    # ---------- 4) 행별 차이 출력 ----------
    for i, row in df.iterrows():
        orig_ntq = row.get("new_query", "")
        new_ntq  = row["noise_query"]        

        print(f"[Row {i:>4}]")
        print(f"  new_query     → {orig_ntq}")
        print(f"  noise_query → {new_ntq}")

    # ---------- 5) 저장 ----------
    out_path = tsv_path.with_stem(tsv_path.stem + "_noise")
    df.to_csv(out_path, sep="\t", index=False, encoding="utf-8")
    print(f"\nSaved TSV with new columns → {out_path}")

if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("Usage: python3 inte_noise.py it2_noise.jsonl it2_nonNR_tc_filtered_gen.tsv")
    main(Path(sys.argv[1]), Path(sys.argv[2]))
