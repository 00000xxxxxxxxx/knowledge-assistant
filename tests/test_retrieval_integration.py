"""检索链路集成测试：真实索引文件 + 假 embedding，不调外部 API。"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.index import VectorIndex  # noqa: E402
from src.retrieve import Retriever  # noqa: E402


class FakeEmbedder:
    """查询向量固定指向第一个维度，方便断言排序。"""

    def encode(self, texts: list[str]) -> np.ndarray:
        return np.tile(np.array([[1.0, 0.0, 0.0]], dtype="float32"), (len(texts), 1))


class FakeReranker:
    """按给定顺序重排，返回 [(下标, 分数)]。"""

    def __init__(self, order: list[int]):
        self.order = order
        self.calls: list[tuple[str, list[str]]] = []

    def rerank(self, query: str, documents: list[str], top_n: int | None = None):
        self.calls.append((query, list(documents)))
        return [(i, 1.0 - 0.01 * k) for k, i in enumerate(self.order)]


def _build_index(tmp_path: Path) -> Path:
    chunks = [
        {"chunk_id": "c1", "doc_id": "d1", "source": "a.md", "title_path": "A > 1", "kind": "text", "text": "标题：A > 1\n\n甲"},
        {"chunk_id": "c2", "doc_id": "d1", "source": "a.md", "title_path": "A > 2", "kind": "text", "text": "标题：A > 2\n\n乙"},
        {"chunk_id": "c3", "doc_id": "d1", "source": "a.md", "title_path": "A > 3", "kind": "text", "text": "标题：A > 3\n\n丙"},
        {"chunk_id": "c4", "doc_id": "d2", "source": "b.md", "title_path": "B > 1", "kind": "text", "text": "标题：B > 1\n\n丁"},
        {"chunk_id": "c5", "doc_id": "d3", "source": "c.md", "title_path": "C > 1", "kind": "text", "text": "标题：C > 1\n\n戊"},
    ]
    # 与前两维的相似度依次递减：c1 > c2 > c3 > c4 > c5
    vectors = np.array(
        [
            [1.0, 0.0, 0.0],
            [0.8, 0.2, 0.0],
            [0.6, 0.4, 0.0],
            [0.4, 0.6, 0.0],
            [0.2, 0.8, 0.0],
        ],
        dtype="float32",
    )
    idx = VectorIndex()
    idx.build(chunks, vectors)
    out = tmp_path / "index"
    idx.save(out)
    return out


def _cfg(tmp_path: Path, **retrieval) -> dict:
    base = {
        "top_k_vector": 5,
        "top_k_bm25": 5,
        "top_k_final": 3,
        "max_per_source": 2,
        "fusion": "rrf",
        "rrf_k": 60,
        "min_score": 0.3,
        "enable_bm25": False,
        "neighbor_expand": 0,
        "guarantee_route_top1": False,
        "enable_rerank": False,
    }
    base.update(retrieval)
    return {
        "retrieval": base,
        "paths": {"index_dir": str(_build_index(tmp_path))},
    }


def test_search_orders_by_cosine_and_attaches_scores(tmp_path):
    r = Retriever(_cfg(tmp_path), embedder=FakeEmbedder())
    hits = r.search("随便问点什么")
    # c3 是 a.md 的第 3 条，被「每文档最多 2 条」配额让位给 c4
    assert [h["chunk_id"] for h in hits] == ["c1", "c2", "c4"]
    assert hits[0]["vector_score"] >= hits[1]["vector_score"] >= hits[2]["vector_score"]
    assert all(h["score"] > 0 for h in hits)


def test_search_respects_per_source_quota(tmp_path):
    r = Retriever(_cfg(tmp_path, max_per_source=1), embedder=FakeEmbedder())
    hits = r.search("问题")
    assert [h["chunk_id"] for h in hits] == ["c1", "c4", "c5"], "同一文档最多进 1 条"


def test_search_returns_at_most_top_k(tmp_path):
    r = Retriever(_cfg(tmp_path, top_k_final=2), embedder=FakeEmbedder())
    assert len(r.search("问题")) == 2


def test_rerank_reorders_candidates(tmp_path):
    fake = FakeReranker([4, 3, 2, 1, 0])
    cfg = _cfg(tmp_path, enable_rerank=True, rerank_top_n=5, max_per_source=2, top_k_final=3)
    r = Retriever(cfg, embedder=FakeEmbedder(), reranker=fake)
    hits = r.search("问题")
    assert len(fake.calls) == 1, "开启重排时应调用一次"
    assert [h["chunk_id"] for h in hits] == ["c5", "c4", "c3"]
    assert hits[0]["rerank_score"] > hits[1]["rerank_score"]
    assert all("rerank_score" in h for h in hits)


def test_rerank_disabled_does_not_call_client(tmp_path):
    fake = FakeReranker([4, 3, 2, 1, 0])
    r = Retriever(_cfg(tmp_path), embedder=FakeEmbedder(), reranker=fake)
    hits = r.search("问题")
    assert fake.calls == []
    assert [h["chunk_id"] for h in hits] == ["c1", "c2", "c4"]
    assert all("rerank_score" not in h for h in hits)
