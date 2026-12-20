"""索引层：Embedding 封装、向量索引、BM25 索引。

手写而非依赖向量数据库的理由（面试可讲）：
- 语料在万级 chunk 以内，numpy 余弦检索完全够用，省掉一个重依赖；
- 每一步都可解释，便于回答"为什么召回不到"这类追问；
- 换 pgvector / Milvus 时，只需替换 VectorIndex 的实现。
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
from openai import OpenAI

from .config import resolve


class Embedder:
    def __init__(self, cfg: dict):
        self.model = cfg["embedding"]["model"]
        self.batch_size = int(cfg["embedding"].get("batch_size", 10))
        # 累计消耗的 token，供成本口径使用（embedding 接口会在 usage 里返回）
        self.total_tokens = 0
        self.last_tokens = 0
        api_key = cfg["embedding"].get("api_key") or os.getenv("EMBEDDING_API_KEY", "")
        if not api_key:
            raise SystemExit("缺少 EMBEDDING_API_KEY，请复制 .env.example 为 .env 并填入密钥。")
        self.client = OpenAI(
            api_key=api_key, base_url=cfg["embedding"]["base_url"], timeout=60, max_retries=2
        )

    def encode(self, texts: list[str]) -> np.ndarray:
        vectors: list[list[float]] = []
        self.last_tokens = 0
        for i in range(0, len(texts), self.batch_size):
            batch = texts[i : i + self.batch_size]
            resp = self.client.embeddings.create(model=self.model, input=batch)
            tokens = int(getattr(getattr(resp, "usage", None), "total_tokens", 0) or 0)
            self.last_tokens += tokens
            self.total_tokens += tokens
            vectors.extend([d.embedding for d in resp.data])
        return np.asarray(vectors, dtype="float32")


def _normalize(mat: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(mat, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return mat / norms


class VectorIndex:
    def __init__(self) -> None:
        self.vectors: np.ndarray | None = None
        self.chunks: list[dict] = []

    def build(self, chunks: list[dict], vectors: np.ndarray) -> None:
        self.vectors = _normalize(vectors)
        self.chunks = chunks

    def search(self, query_vec: np.ndarray, top_k: int) -> list[tuple[float, dict]]:
        if self.vectors is None or not self.chunks:
            return []
        q = _normalize(query_vec.reshape(1, -1))
        scores = (self.vectors @ q.T).reshape(-1)
        order = np.argsort(-scores)[:top_k]
        return [(float(scores[i]), self.chunks[i]) for i in order]

    def save(self, out_dir: Path) -> None:
        out_dir.mkdir(parents=True, exist_ok=True)
        np.save(out_dir / "vectors.npy", self.vectors)
        with open(out_dir / "chunks.json", "w", encoding="utf-8") as f:
            json.dump(self.chunks, f, ensure_ascii=False)

    @classmethod
    def load(cls, out_dir: Path) -> "VectorIndex":
        idx = cls()
        idx.vectors = np.load(out_dir / "vectors.npy")
        with open(out_dir / "chunks.json", "r", encoding="utf-8") as f:
            idx.chunks = json.load(f)
        return idx


def tokenize_zh(text: str) -> list[str]:
    """中文不分词的轻量替代：字符 bigram。零依赖，对专有名词检索够用。"""
    t = text.lower()
    return [t[i : i + 2] for i in range(len(t) - 1)]


class BM25Index:
    def __init__(self) -> None:
        self.bm25 = None
        self.chunks: list[dict] = []

    def build(self, chunks: list[dict]) -> None:
        from rank_bm25 import BM25Okapi

        self.chunks = chunks
        self.bm25 = BM25Okapi([tokenize_zh(c["text"]) for c in chunks])

    def search(self, query: str, top_k: int) -> list[tuple[float, dict]]:
        if self.bm25 is None:
            return []
        scores = self.bm25.get_scores(tokenize_zh(query))
        order = np.argsort(-scores)[:top_k]
        return [(float(scores[i]), self.chunks[i]) for i in order]


def build_index(cfg: dict) -> VectorIndex:
    parsed = resolve(cfg["corpus"]["parsed_dir"]) / "chunks.jsonl"
    if not parsed.exists():
        raise SystemExit("未找到 chunks.jsonl，请先执行 ingest。")

    with open(parsed, "r", encoding="utf-8") as f:
        chunks = [json.loads(line) for line in f if line.strip()]

    embedder = Embedder(cfg)
    vectors = embedder.encode([c["text"] for c in chunks])

    idx = VectorIndex()
    idx.build(chunks, vectors)
    idx.save(resolve(cfg["paths"]["index_dir"]))
    return idx
