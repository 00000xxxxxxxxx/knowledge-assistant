"""单条查询的检索诊断：看向量 / BM25 / 融合三路的排名，定位召回失败原因。

用法：
    python scripts/diagnose_retrieval.py --query "Vue 靠什么机制自动更新页面？"
    python scripts/diagnose_retrieval.py --query "..." --gold vue-guide/introduction.md
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.config import load_config, resolve  # noqa: E402
from src.index import BM25Index, Embedder, VectorIndex, _normalize  # noqa: E402
from src.retrieve import rrf_fuse  # noqa: E402


def brief(c: dict, n: int = 60) -> str:
    return c["text"].replace("\n", " ")[:n]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--query", required=True)
    ap.add_argument("--gold", default="", help="gold 文档，用于打印它的最佳排名")
    ap.add_argument("--pool", type=int, default=20)
    ap.add_argument("--show", type=int, default=8)
    args = ap.parse_args()

    cfg = load_config()
    idx = VectorIndex.load(resolve(cfg["paths"]["index_dir"]))
    chunks = idx.chunks
    by_id = {c["chunk_id"]: c for c in chunks}
    embedder = Embedder(cfg)
    q = _normalize(embedder.encode([args.query]))[0]

    scores = idx.vectors @ q
    order = scores.argsort()[::-1][: args.pool]
    vec = [(chunks[i]["chunk_id"], float(scores[i])) for i in order]

    bm25 = BM25Index()
    bm25.build(chunks)
    bm = [(c["chunk_id"], s) for s, c in bm25.search(args.query, args.pool)]

    fused = rrf_fuse([[cid for cid, _ in vec], [cid for cid, _ in bm]], cfg["retrieval"].get("rrf_k", 60))
    merged = sorted(fused, key=lambda cid: fused[cid], reverse=True)

    print(f"\n查询：{args.query}\n")
    print("== 向量 top ==")
    for r, (cid, s) in enumerate(vec[: args.show], start=1):
        c = by_id[cid]
        print(f"{r:>2}. {s:.3f} {c['source']} > {c['title_path']} | {brief(c)}")

    print("\n== BM25 top ==")
    for r, (cid, s) in enumerate(bm[: args.show], start=1):
        c = by_id[cid]
        print(f"{r:>2}. {s:.3f} {c['source']} > {c['title_path']} | {brief(c)}")

    print("\n== 融合 top ==")
    for r, cid in enumerate(merged[: args.show], start=1):
        c = by_id[cid]
        print(f"{r:>2}. {fused[cid]:.5f} {c['source']} > {c['title_path']} | {brief(c)}")

    if args.gold:
        vec_rank = next((i for i, (cid, _) in enumerate(vec, 1) if by_id[cid]["source"] == args.gold), None)
        bm_rank = next((i for i, (cid, _) in enumerate(bm, 1) if by_id[cid]["source"] == args.gold), None)
        fuse_rank = next((i for i, cid in enumerate(merged, 1) if by_id[cid]["source"] == args.gold), None)
        print(f"\n== gold 文档 {args.gold} 的最佳排名 ==\n向量 {vec_rank} / BM25 {bm_rank} / 融合 {fuse_rank}（池 {args.pool}）")


if __name__ == "__main__":
    main()
