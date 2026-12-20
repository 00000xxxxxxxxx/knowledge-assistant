"""检索层：向量召回 + 可选 BM25，用 RRF 融合。

为什么用 RRF 而不是加权求和（面试可讲）：
- 两路分数量纲不同（余弦相似度 vs BM25 分数），直接加权需要归一化，且权重随语料漂移；
- RRF 只看排名，k 值稳定，几乎不需要调参；
- 实测在专有名词/错误码类查询上，比纯向量召回多召回 1-2 条关键片段。
"""
from __future__ import annotations

import numpy as np

from .config import resolve
from .index import BM25Index, Embedder, VectorIndex


def rrf_fuse(rankings: list[list[str]], k: int = 60) -> dict[str, float]:
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, chunk_id in enumerate(ranking):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (k + rank + 1)
    return scores


class Retriever:
    def __init__(self, cfg: dict, embedder: Embedder | None = None, reranker=None):
        self.cfg = cfg
        self.vec = VectorIndex.load(resolve(cfg["paths"]["index_dir"]))
        # 允许注入 embedder：单测里用假向量，避免依赖外部 API
        self.embedder = embedder or Embedder(cfg)
        # 重排由 enable_rerank 决定是否启用；注入的 reranker 只在开启时生效
        self.reranker = None
        if cfg["retrieval"].get("enable_rerank"):
            self.reranker = reranker
            if self.reranker is None:
                from .rerank import RerankClient

                self.reranker = RerankClient(cfg)
        self.by_id = {c["chunk_id"]: c for c in self.vec.chunks}
        self.row = {c["chunk_id"]: i for i, c in enumerate(self.vec.chunks)}
        # 同一文档内按切分顺序记录后继片段，供邻居扩展使用
        self.next_chunk: dict[str, str] = {}
        for a, b in zip(self.vec.chunks, self.vec.chunks[1:]):
            if a["source"] == b["source"]:
                self.next_chunk[a["chunk_id"]] = b["chunk_id"]
        self.bm25: BM25Index | None = None
        if cfg["retrieval"].get("enable_bm25"):
            self.bm25 = BM25Index()
            self.bm25.build(self.vec.chunks)

    @staticmethod
    def _cap_per_source(
        order: list[str], by_id: dict[str, dict], top_k: int, max_per_source: int
    ) -> list[str]:
        """限制单个文档进入上下文的片段数。

        RRF 融合会把同主题另一页面的片段推进前 5，模型于是把引用分散到
        "主题相关但没给出结论"的片段上，引用可追溯率明显下降。按文档配额
        可以把名额让给真正独立的其他来源。
        """
        if max_per_source <= 0:
            return order[:top_k]
        picked: list[str] = []
        counts: dict[str, int] = {}
        for chunk_id in order:
            source = by_id[chunk_id]["source"]
            if counts.get(source, 0) >= max_per_source:
                continue
            counts[source] = counts.get(source, 0) + 1
            picked.append(chunk_id)
            if len(picked) >= top_k:
                break
        return picked

    @staticmethod
    def _guarantee_route_top1(
        picked: list[str], route_tops: list[str], top_k: int
    ) -> list[str]:
        """单路第 1 名视为强信号：被配额挤掉时，替换掉列表末尾的一条。

        q76 就是这种情况：答案片段「类型扩展的位置」BM25 排第 1、向量排第 178，
        融合后排第 8，又被"每文档 2 条"配额挡在上下文外。任一路的第 1 名
        往往是唯一提到关键结论的片段，值得占一个固定名额。
        代价是允许突破配额 1 条、牺牲一条来源多样性，是否值得以端到端
        引用指标为准（见 README 的对比表）。
        """
        tops = [c for i, c in enumerate(route_tops) if c and c not in route_tops[:i]]
        missing = [c for c in tops if c not in picked]
        if not missing or top_k <= 0:
            return picked
        keep = max(top_k - len(missing), 0)
        return [c for c in picked if c not in missing][:keep] + missing

    def search(self, query: str) -> list[dict]:
        r = self.cfg["retrieval"]
        qvec = self.embedder.encode([query])[0]
        # 记录本次查询向量消耗的 token，供成本口径统计（拒答题也花了这一次 embedding）
        self.last_embedding_tokens = int(getattr(self.embedder, "last_tokens", 0) or 0)
        qnorm = float(np.linalg.norm(qvec)) or 1.0

        vec_hits = self.vec.search(qvec, r["top_k_vector"])
        rankings = [[c["chunk_id"] for _, c in vec_hits]]
        by_id = {c["chunk_id"]: c for _, c in vec_hits}

        if self.bm25 is not None:
            bm_hits = self.bm25.search(query, r["top_k_bm25"])
            rankings.append([c["chunk_id"] for _, c in bm_hits])
            by_id.update({c["chunk_id"]: c for _, c in bm_hits})

        fused = rrf_fuse(rankings, r.get("rrf_k", 60))
        order = sorted(fused, key=lambda cid: fused[cid], reverse=True)

        # 重排：拿融合后的前 rerank_top_n 条精排，重排结果前置，未参评的按原序跟上
        rerank_scores: dict[str, float] = {}
        if self.reranker is not None:
            pool = order[: int(r.get("rerank_top_n", 20))]
            ranked = self.reranker.rerank(
                query, [by_id[c]["text"] for c in pool], top_n=len(pool)
            )
            if ranked:
                picked = [pool[i] for i, _ in ranked if 0 <= i < len(pool)]
                seen = set(picked)
                order = picked + [c for c in order if c not in seen]
                rerank_scores = {pool[i]: s for i, s in ranked}

        order = self._cap_per_source(order, by_id, r["top_k_final"], r.get("max_per_source", 0))
        if r.get("guarantee_route_top1"):
            order = self._guarantee_route_top1(
                order,
                [vec_hits[0][1]["chunk_id"]] + ([bm_hits[0][1]["chunk_id"]] if self.bm25 else []),
                r["top_k_final"],
            )

        results: list[dict] = []
        for chunk_id in order:
            chunk = dict(by_id[chunk_id])
            chunk["score"] = round(fused[chunk_id], 6)
            vs = next((s for s, c in vec_hits if c["chunk_id"] == chunk_id), None)
            if vs is None:
                # 保送的片段可能不在向量 top-k 里，用全量索引补算，避免 trace 里显示成 0
                vs = float(self.vec.vectors[self.row[chunk_id]] @ qvec) / qnorm
            chunk["vector_score"] = round(vs, 4)
            if chunk_id in rerank_scores:
                chunk["rerank_score"] = round(rerank_scores[chunk_id], 4)
            results.append(chunk)

        n_exp = int(r.get("neighbor_expand", 0))
        n_anchor = int(r.get("neighbor_anchors", 1))
        if n_exp <= 0:
            return results

        # 邻居扩展：切分常把一节的正文和代码拆成相邻片段，命中的往往只是其中一半。
        # 按文档内顺序补上后继片段，保证上下文里有完整解释。只对靠前的命中做扩展，
        # 否则上下文翻倍，延迟和引用分散都会明显变差（实测见 README）。
        expanded: list[dict] = []
        seen = {c["chunk_id"] for c in results}
        for pos, anchor in enumerate(results):
            expanded.append(anchor)
            if pos >= n_anchor:
                continue
            cur = anchor
            for _ in range(n_exp):
                nxt = self.next_chunk.get(cur["chunk_id"])
                if not nxt or nxt in seen:
                    break
                neighbor = dict(self.by_id[nxt])
                neighbor["score"] = 0.0
                neighbor["vector_score"] = round(
                    float(self.vec.vectors[self.row[nxt]] @ qvec) / qnorm, 4
                )
                neighbor["neighbor_of"] = anchor["chunk_id"]
                expanded.append(neighbor)
                seen.add(nxt)
                cur = neighbor
        return expanded
