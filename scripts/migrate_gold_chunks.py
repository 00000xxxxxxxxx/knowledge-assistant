"""切分规则变化后，把 golden.jsonl 的 `_chunk_id` 迁移到新 chunks。

为什么需要：chunk_id 由 `doc_id-sec_idx-sub_idx` 组成，改切分（比如代码块
改成按行切）就会重排；金标里记录的是旧 id，直接重跑会让「片段命中」全部
判错。这个脚本按正文相似度把旧 id 映射到新片段。

用法：
    python scripts/migrate_gold_chunks.py --old data/parsed/chunks_prev.jsonl --dry-run
    python scripts/migrate_gold_chunks.py --old data/parsed/chunks_prev.jsonl

匹配顺序（宁缺毋滥）：
    1. 旧 id 在新 chunks 里仍存在 → 不动；
    2. 旧片段正文（去标题前缀、压空白）完整出现在某个新片段里 → 采用；
    3. 同文档内序列相似度 >= 阈值（默认 0.6）→ 采用最相似的一条；
    4. 都不行 → 按相同标题路径找最佳，再不行就删掉 `_chunk_id` 并打印，
       避免留下一个永远命不中的旧 id 污染片段命中指标。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

TITLE_PREFIX_RE = re.compile(r"^标题：[^\n]*\n+")


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def body_of(text: str) -> str:
    return TITLE_PREFIX_RE.sub("", text)


def norm(text: str) -> str:
    return re.sub(r"\s+", "", text)


def pick_match(old_chunk: dict, candidates: list[dict], threshold: float) -> tuple[dict | None, float, str]:
    """在 candidates 中找与旧片段最接近的一条，返回 (chunk, 分数, 依据)。"""
    ob = norm(body_of(old_chunk["text"]))
    best, best_score = None, 0.0
    for cand in candidates:
        nb = norm(body_of(cand["text"]))
        if len(ob) >= 20 and ob in nb:
            return cand, 2.0, "contained"
        score = SequenceMatcher(None, ob, nb).ratio()
        if score > best_score:
            best, best_score = cand, score
    if best is not None and best_score >= threshold:
        return best, best_score, "similar"

    same_title = [c for c in candidates if c["title_path"] == old_chunk["title_path"]]
    if same_title:
        titled = max(same_title, key=lambda c: SequenceMatcher(None, ob, norm(body_of(c["text"]))).ratio())
        if len(same_title) == 1:
            return titled, 1.0, "same-title"

    return None, best_score, "lost"


def main() -> None:
    parser = argparse.ArgumentParser(description="迁移金标 _chunk_id")
    parser.add_argument("--old", default="data/parsed/chunks_prev.jsonl", help="旧 chunks 备份")
    parser.add_argument("--chunks", default="data/parsed/chunks.jsonl", help="新 chunks")
    parser.add_argument("--gold", default="golden.jsonl")
    parser.add_argument("--threshold", type=float, default=0.6)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    old_path, new_path, gold_path = ROOT / args.old, ROOT / args.chunks, ROOT / args.gold
    if not old_path.exists():
        raise SystemExit(f"找不到旧 chunks：{old_path}（重建前请先备份 chunks.jsonl）")

    old = {c["chunk_id"]: c for c in load_jsonl(old_path)}
    new_chunks = load_jsonl(new_path)
    new_ids = {c["chunk_id"] for c in new_chunks}
    by_source: dict[str, list[dict]] = {}
    for c in new_chunks:
        by_source.setdefault(c["source"], []).append(c)

    gold = load_jsonl(gold_path)
    stats = {"unchanged": 0, "migrated": 0, "lost": 0}
    changes: list[tuple[str, str, str, float, str]] = []
    lost: list[str] = []

    for item in gold:
        cid = item.get("_chunk_id")
        if not cid:
            continue
        if cid in new_ids:
            stats["unchanged"] += 1
            continue
        old_chunk = old.get(cid)
        if old_chunk is None:
            stats["lost"] += 1
            lost.append(f"{item['id']} {cid}（旧备份里没有）")
            continue
        match, score, how = pick_match(old_chunk, by_source.get(old_chunk["source"], []), args.threshold)
        if match is None:
            stats["lost"] += 1
            lost.append(f"{item['id']} {cid}（最佳相似度 {score:.2f}）")
            if not args.dry_run:
                item.pop("_chunk_id", None)
            continue
        stats["migrated"] += 1
        changes.append((item["id"], cid, match["chunk_id"], score, how))
        if not args.dry_run:
            item["_chunk_id"] = match["chunk_id"]

    print(f"未变 {stats['unchanged']} 条，迁移 {stats['migrated']} 条，失配 {stats['lost']} 条")
    for qid, src, dst, score, how in changes:
        print(f"  {qid}: {src} -> {dst}  ({how}, {score:.2f})")
    if lost:
        print("失配（已移除 _chunk_id，片段命中分母会缩小）：")
        for line in lost:
            print("  " + line)

    if args.dry_run:
        print("\n[dry-run] 未写回 golden.jsonl")
        return
    with open(gold_path, "w", encoding="utf-8") as fh:
        for item in gold:
            fh.write(json.dumps(item, ensure_ascii=False) + "\n")
    print(f"\n已写回 {gold_path}")


if __name__ == "__main__":
    main()
