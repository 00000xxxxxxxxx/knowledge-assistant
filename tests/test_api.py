"""HTTP 层单测：参数校验、上游异常映射、健康检查。不启动真实 lifespan。"""
from __future__ import annotations

import sys
from types import SimpleNamespace
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import src.api as api  # noqa: E402


class _Retriever:
    def __init__(self, chunks: list[dict] | None = None, fail: Exception | None = None):
        self.chunks = chunks or []
        self.vec = SimpleNamespace(chunks=self.chunks)
        self.fail = fail
        self.queries: list[str] = []

    def search(self, query: str) -> list[dict]:
        self.queries.append(query)
        if self.fail:
            raise self.fail
        return self.chunks


class _LLM:
    def chat(self, system: str, user: str):
        return "答案 [1]", {"prompt_tokens": 1, "completion_tokens": 1, "latency_ms": 1}


@pytest.fixture(autouse=True)
def reset_state():
    api._state.clear()
    yield
    api._state.clear()


def _client() -> TestClient:
    # 不用 with：跳过 lifespan，避免加载真实索引与密钥
    return TestClient(api.app)


def test_health_reports_chunk_count():
    api._state["retriever"] = _Retriever(chunks=[{"chunk_id": "c1"}])
    resp = _client().get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"ok": True, "chunks": 1}


def test_ask_rejects_blank_question():
    resp = _client().post("/ask", json={"question": "   "})
    assert resp.status_code == 400
    assert "不能为空" in resp.json()["detail"]


def test_ask_returns_503_before_startup():
    resp = _client().post("/ask", json={"question": "问题"})
    assert resp.status_code == 503


def test_ask_maps_upstream_error_to_502():
    api._state.update(
        retriever=_Retriever(fail=RuntimeError("402 余额不足")),
        llm=_LLM(),
        cfg={"retrieval": {"min_score": 0.3}, "paths": {"trace_dir": "unused"}},
    )
    resp = _client().post("/ask", json={"question": "问题"})
    assert resp.status_code == 502
    assert "余额不足" in resp.json()["detail"]


def test_ask_strips_question_and_answers(tmp_path):
    retriever = _Retriever(
        chunks=[
            {
                "chunk_id": "c1",
                "source": "a.md",
                "title_path": "指南 > 安装",
                "kind": "text",
                "text": "正文",
                "vector_score": 0.9,
                "score": 0.02,
            }
        ]
    )
    api._state.update(
        retriever=retriever,
        llm=_LLM(),
        cfg={"retrieval": {"min_score": 0.3}, "paths": {"trace_dir": str(tmp_path / "traces")}},
    )
    resp = _client().post("/ask", json={"question": "  怎么安装？  "})
    assert resp.status_code == 200
    assert resp.json()["refused"] is False
    assert retriever.queries == ["怎么安装？"], "首尾空白应在入口被去掉"
