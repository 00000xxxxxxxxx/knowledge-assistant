"""生成层单测：用假 retriever / 假 LLM 覆盖拒答与上下文拼装，不调真模型。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.generate import REFUSAL_TEXT, SYSTEM_PROMPT, answer, build_context  # noqa: E402


class FakeRetriever:
    def __init__(self, chunks: list[dict]):
        self.chunks = chunks
        self.queries: list[str] = []

    def search(self, query: str) -> list[dict]:
        self.queries.append(query)
        return self.chunks


class FakeLLM:
    def __init__(self, reply: str):
        self.reply = reply
        self.calls: list[tuple[str, str]] = []

    def chat(self, system: str, user: str) -> tuple[str, dict]:
        self.calls.append((system, user))
        return self.reply, {"prompt_tokens": 10, "completion_tokens": 5, "latency_ms": 5}


def _chunk(cid: str, score: float, source: str = "a.md", title: str = "指南 > 安装") -> dict:
    return {
        "chunk_id": cid,
        "source": source,
        "title_path": title,
        "kind": "code",
        "text": f"标题：{title}\n\n正文 {cid}",
        "vector_score": score,
        "score": 0.02,
    }


def _cfg(tmp_path: Path, min_score: float = 0.3) -> dict:
    return {"retrieval": {"min_score": min_score}, "paths": {"trace_dir": str(tmp_path / "traces")}}


def test_low_score_refuses_without_calling_llm(tmp_path):
    llm = FakeLLM("不该被调用")
    res = answer("问题", FakeRetriever([_chunk("c1", 0.2)]), llm, _cfg(tmp_path), save_trace=False)
    assert res["refused"] is True
    assert res["answer"] == REFUSAL_TEXT
    assert res["sources"] == []
    assert res["retrieved"] == ["c1"]
    assert llm.calls == [], "低于阈值应直接拒答，不能调模型"


def test_empty_retrieval_refuses(tmp_path):
    res = answer("问题", FakeRetriever([]), FakeLLM("x"), _cfg(tmp_path), save_trace=False)
    assert res["refused"] is True and res["sources"] == []


def test_build_context_has_index_and_metadata():
    text = build_context([_chunk("c1", 0.9), _chunk("c2", 0.8, source="b.md", title="状态 > ref")])
    assert "[1] 来源：a.md｜章节：指南 > 安装｜类型：code" in text
    assert "[2] 来源：b.md｜章节：状态 > ref｜类型：code" in text
    assert text.index("[1]") < text.index("[2]")


def test_answer_passes_context_and_returns_sources(tmp_path):
    llm = FakeLLM("安装步骤见 [1]。")
    res = answer("怎么安装？", FakeRetriever([_chunk("c1", 0.8)]), llm, _cfg(tmp_path))
    assert res["refused"] is False
    assert res["sources"][0]["idx"] == 1
    assert res["sources"][0]["chunk_id"] == "c1"
    assert res["usage"]["prompt_tokens"] == 10
    system, user = llm.calls[0]
    assert system == SYSTEM_PROMPT
    assert "怎么安装？" in user and "正文 c1" in user
    traces = list((tmp_path / "traces").glob("*.json"))
    assert len(traces) == 1
    assert json.loads(traces[0].read_text(encoding="utf-8"))["answer"] == "安装步骤见 [1]。"


def test_model_side_refusal_is_detected(tmp_path):
    res = answer("问题", FakeRetriever([_chunk("c1", 0.8)]), FakeLLM(REFUSAL_TEXT), _cfg(tmp_path), save_trace=False)
    assert res["refused"] is True


def test_rewrite_used_for_retrieval_when_enabled(tmp_path):
    retriever = FakeRetriever([_chunk("c1", 0.8)])
    llm = FakeLLM("安装 Vue 3 需要 Node.js 吗？")
    cfg = _cfg(tmp_path)
    cfg["retrieval"]["enable_rewrite"] = True
    res = answer(
        "那要 Node 吗？",
        retriever,
        llm,
        cfg,
        save_trace=False,
        history=[{"question": "怎么安装 Vue？", "answer": "用 npm 或 CDN。"}],
    )
    assert retriever.queries == ["安装 Vue 3 需要 Node.js 吗？"], "检索应使用改写后的问题"
    assert res["rewritten_question"] == "安装 Vue 3 需要 Node.js 吗？"
    assert res["question"] == "那要 Node 吗？", "回答仍记录用户原话"


def test_rewrite_skipped_without_history(tmp_path):
    retriever = FakeRetriever([_chunk("c1", 0.8)])
    llm = FakeLLM("答案 [1]")
    cfg = _cfg(tmp_path)
    cfg["retrieval"]["enable_rewrite"] = True
    res = answer("那要 Node 吗？", retriever, llm, cfg, save_trace=False)
    assert retriever.queries == ["那要 Node 吗？"]
    assert res["rewritten_question"] is None
    assert len(llm.calls) == 1, "没有历史时不应多调一次改写"


class SeqLLM:
    """按顺序返回预设回答，用来测「无引用 → 重试」这条路径。"""

    def __init__(self, replies: list[str]):
        self.replies = list(replies)
        self.calls: list[tuple[str, str]] = []

    def chat(self, system: str, user: str) -> tuple[str, dict]:
        self.calls.append((system, user))
        reply = self.replies.pop(0) if self.replies else "兜底 [1]"
        return reply, {"prompt_tokens": 10, "completion_tokens": 5, "latency_ms": 5}


def test_missing_citation_triggers_one_retry(tmp_path):
    llm = SeqLLM(["安装很简单。", "安装需要 Node.js [1]。"])
    res = answer("怎么安装？", FakeRetriever([_chunk("c1", 0.8)]), llm, _cfg(tmp_path), save_trace=False)
    assert res["citation_retried"] is True
    assert len(llm.calls) == 2, "无引用的回答应触发一次重写请求"
    assert res["answer"] == "安装需要 Node.js [1]。"
    assert res["usage"]["prompt_tokens"] == 20, "两次调用的 token 应累加"


def test_cited_answer_not_retried(tmp_path):
    llm = SeqLLM(["安装需要 Node.js [1]。"])
    res = answer("怎么安装？", FakeRetriever([_chunk("c1", 0.8)]), llm, _cfg(tmp_path), save_trace=False)
    assert res["citation_retried"] is False
    assert len(llm.calls) == 1, "已有引用时不应多调模型"


def test_trace_write_failure_does_not_break_answer(tmp_path):
    """trace 目录不可写时，已经生成好的回答必须照常返回。"""
    blocker = tmp_path / "trace_as_file"
    blocker.write_text("occupied", encoding="utf-8")
    cfg = {
        "retrieval": {"min_score": 0.3},
        "paths": {"trace_dir": str(blocker)},
    }
    res = answer("怎么安装？", FakeRetriever([_chunk("c1", 0.8)]), FakeLLM("安装步骤见 [1]。"), cfg)
    assert res["refused"] is False
    assert res["answer"] == "安装步骤见 [1]。"
