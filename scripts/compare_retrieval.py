"""检索对比实验：纯向量 / 纯 BM25 / RRF 融合。

只跑检索，不调生成模型，所以可以在几十秒内跑完 77 条正样本。
指标口径：
- 文档命中@k：gold_sources 里的文档出现在前 k 条结果中；
- 片段命中@k：出题时对应的原始 chunk 出现在前 k 条（更严格，能区分同文档内的排序）；
- MRR@5：第一个正确文档的排名倒数，衡量排序质量而非"有没有"。

计算部分抽成 compute(cfg)，供 scripts/ci_gate.py 复用；直接运行则打印并写
retrieval_compare.md。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.config import load_config, resolve
from src.index import BM25Index, Embedder, VectorIndex, _normalize
from src.retrieve import Retriever, rrf_fuse


def _load_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def compute(cfg: dict) -> dict:
    """跑四种检索方式，返回 rows 与样本/语料规模。"""
    idx = VectorIndex.load(resolve(cfg["paths"]["index_dir"]))
    chunks = idx.chunks
    chunk_ids = [c["chunk_id"] for c in chunks]
    by_id = {c["chunk_id"]: c for c in chunks}

    golden = _load_jsonl(ROOT / "golden.jsonl")
    pos = [g for g in golden if not g["should_refuse"]]

    cand: dict[str, str] = {}
    cand_path = ROOT / "golden_candidates.jsonl"
    if cand_path.exists():
        for c in _load_jsonl(cand_path):
            cand[c["question"]] = c.get("_chunk_id", "")

    def gold_chunk_id(g: dict) -> str:
        """出题片段 id：新条目存在 golden.jsonl 里，早期条目回退到候选文件。"""
        return g.get("_chunk_id") or cand.get(g["question"], "")

    embedder = Embedder(cfg)
    qmat = _normalize(embedder.encode([g["question"] for g in pos]))
    sims = qmat @ idx.vectors.T

    bm25 = BM25Index()
    bm25.build(chunks)

    topk = cfg["retrieval"]["top_k_final"]
    pool = cfg["retrieval"]["top_k_vector"]

    def vec_ranking(i: int) -> list[str]:
        order = np.argsort(-sims[i])[:pool]
        return [chunk_ids[j] for j in order]

    def bm_ranking(q: str) -> list[str]:
        return [c["chunk_id"] for _, c in bm25.search(q, pool)]

    def rrf_ranking(i: int, q: str) -> list[str]:
        fused = rrf_fuse([vec_ranking(i), bm_ranking(q)], cfg["retrieval"].get("rrf_k", 60))
        return sorted(fused, key=lambda cid: fused[cid], reverse=True)

    def capped_ranking(i: int, q: str) -> list[str]:
        picked = Retriever._cap_per_source(
            rrf_ranking(i, q), by_id, topk, cfg["retrieval"].get("max_per_source", 0)
        )
        if cfg["retrieval"].get("guarantee_route_top1"):
            picked = Retriever._guarantee_route_top1(
                picked, [vec_ranking(i)[0], bm_ranking(q)[0]], topk
            )
        return picked

    def score(mode: str, rankings: list[list[str]]) -> dict:
        d1 = d5 = c5 = 0
        chunk_n = 0
        mrr = 0.0
        misses = []
        for g, ranking in zip(pos, rankings):
            top = ranking[:topk]
            srcs = [by_id[cid]["source"] for cid in top]
            gold = set(g["gold_sources"])
            d1 += int(bool(gold & set(srcs[:1])))
            d5 += int(bool(gold & set(srcs)))
            gid = gold_chunk_id(g)
            if gid:
                chunk_n += 1
                c5 += int(gid in top)
            rank = next((r for r, s in enumerate(srcs, start=1) if s in gold), None)
            if rank:
                mrr += 1.0 / rank
            else:
                misses.append(g["id"])
        n = len(pos)
        return {
            "方式": mode,
            "文档命中@1": round(d1 / n, 3),
            "文档命中@5": round(d5 / n, 3),
            "片段命中@5": round(c5 / chunk_n, 3) if chunk_n else 0.0,
            "MRR@5": round(mrr / n, 3),
            "未命中": ",".join(misses) or "-",
            "_chunk_n": chunk_n,
        }

    rows = [
        score("纯向量", [vec_ranking(i) for i in range(len(pos))]),
        score("纯 BM25", [bm_ranking(g["question"]) for g in pos]),
        score("RRF 融合", [rrf_ranking(i, g["question"]) for i, g in enumerate(pos)]),
        score(
            f"RRF+每文档{cfg['retrieval'].get('max_per_source', 0)}条",
            [capped_ranking(i, g["question"]) for i, g in enumerate(pos)],
        ),
    ]
    return {"rows": rows, "pos_n": len(pos), "chunk_total": len(chunks), "chunk_n": rows[0]["_chunk_n"]}


def render(meta: dict) -> str:
    rows = meta["rows"]
    header = ["方式", "文档命中@1", "文档命中@5", "片段命中@5", "MRR@5", "未命中"]
    lines = [
        "# 检索对比：纯向量 / 纯 BM25 / RRF",
        "",
        f"样本：{meta['pos_n']} 条正样本，语料 {meta['chunk_total']} 个 chunk。",
        f"片段命中@5 只在保留出题片段记录的 {meta['chunk_n']} 条上统计。",
        "",
        "| " + " | ".join(header) + " |",
        "|" + "---|" * len(header),
    ]
    for r in rows:
        lines.append("| " + " | ".join(str(r[h]) for h in header) + " |")
    lines += [
        "",
        "- 文档命中@5：gold_sources 中任一文档进入前 5。",
        "- 片段命中@5：出题时的原始 chunk 进入前 5，更严格。",
        "- 未命中：该方式下前 5 条完全没出现正确文档的题号。",
        "- 每文档 N 条：RRF 结果按 source 配额后重排，用于约束同一页面的片段挤占上下文。",
    ]
    return "\n".join(lines)


def main() -> None:
    cfg = load_config()
    meta = compute(cfg)
    for r in meta["rows"]:
        print(
            f"{r['方式']:>8} | 文档@1={r['文档命中@1']:.3f} 文档@5={r['文档命中@5']:.3f} "
            f"片段@5={r['片段命中@5']:.3f} MRR={r['MRR@5']:.3f} 未命中={r['未命中']}"
        )
    out = ROOT / "retrieval_compare.md"
    out.write_text(render(meta), encoding="utf-8")
    print(f"\n写入 {out}")


if __name__ == "__main__":
    main()
