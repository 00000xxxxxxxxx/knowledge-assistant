"""把人工审核通过的候选合并进 golden.jsonl，不覆盖已有条目。

用法：
    python scripts/merge_golden.py                     # 合并全部候选
    python scripts/merge_golden.py --drop p09,p10      # 审核时剔除的候选

合并后保留 _chunk_id / _title_path，供下次扩标注时判断章节是否已被覆盖；
_excerpt / _kind 只用于审核，不入库。
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def next_index(rows: list[dict], prefix: str) -> int:
    nums = [int(r["id"][1:]) for r in rows if re.fullmatch(rf"{prefix}\d+", r.get("id", ""))]
    return max(nums, default=0) + 1


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidates", default="golden_candidates.jsonl")
    ap.add_argument("--golden", default="golden.jsonl")
    ap.add_argument("--drop", default="", help="逗号分隔的候选 id，如 p09,p10")
    args = ap.parse_args()

    golden = load(ROOT / args.golden)
    cands = load(ROOT / args.candidates)
    drop = {x.strip() for x in args.drop.split(",") if x.strip()}
    known = {r["question"] for r in golden}

    pos = [r for r in cands if not r["should_refuse"] and r["id"] not in drop]
    neg = [r for r in cands if r["should_refuse"]]

    q_idx, n_idx = next_index(golden, "q"), next_index(golden, "n")
    added = {"q": 0, "n": 0}
    for r in pos:
        if r["question"] in known:
            continue
        golden.append(
            {
                "question": r["question"],
                "gold_sources": r["gold_sources"],
                "should_refuse": False,
                "expected_keywords": r["expected_keywords"],
                "id": f"q{q_idx:02d}",
                "_chunk_id": r.get("_chunk_id", ""),
                "_title_path": r.get("_title_path", ""),
            }
        )
        q_idx += 1
        added["q"] += 1
    for r in neg:
        if r["question"] in known:
            continue
        golden.append(
            {
                "question": r["question"],
                "gold_sources": [],
                "should_refuse": True,
                "expected_keywords": [],
                "id": f"n{n_idx:02d}",
                "_chunk_id": "",
                "_title_path": "",
            }
        )
        n_idx += 1
        added["n"] += 1

    with open(ROOT / args.golden, "w", encoding="utf-8") as f:
        for r in golden:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    total_pos = sum(1 for r in golden if not r["should_refuse"])
    print(f"新增 正样本 {added['q']} 条 / 负样本 {added['n']} 条")
    print(f"当前 golden.jsonl：{len(golden)} 条（正 {total_pos} / 负 {len(golden) - total_pos}）")


if __name__ == "__main__":
    main()
