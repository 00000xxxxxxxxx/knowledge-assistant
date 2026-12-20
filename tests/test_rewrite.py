"""多轮查询重写单测：正常改写、引号清洗、各种回退。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.rewrite import rewrite_query  # noqa: E402


class FakeLLM:
    def __init__(self, reply: str = "", boom: bool = False):
        self.reply = reply
        self.boom = boom
        self.calls: list[tuple[str, str]] = []

    def chat(self, system: str, user: str):
        self.calls.append((system, user))
        if self.boom:
            raise RuntimeError("上游超时")
        return self.reply, {}


CFG = {"retrieval": {"rewrite_max_history": 5}}
HISTORY = [{"question": "怎么安装 Vue？", "answer": "用 npm 或 CDN。"}]


def test_no_history_returns_question_without_calling_llm():
    llm = FakeLLM("不该被调用")
    assert rewrite_query("那要 Node 吗？", [], llm, CFG) == "那要 Node 吗？"
    assert llm.calls == []


def test_followup_is_rewritten():
    llm = FakeLLM("安装 Vue 3 需要 Node.js 吗？")
    out = rewrite_query("那要 Node 吗？", HISTORY, llm, CFG)
    assert out == "安装 Vue 3 需要 Node.js 吗？"
    system, user = llm.calls[0]
    assert "独立检索" in system
    assert "怎么安装 Vue？" in user
    assert "最新提问：那要 Node 吗？" in user


def test_quotes_are_stripped():
    llm = FakeLLM("“安装 Vue 3 需要 Node.js 吗？”")
    assert rewrite_query("那要 Node 吗？", HISTORY, llm, CFG) == "安装 Vue 3 需要 Node.js 吗？"


def test_error_falls_back_to_original():
    llm = FakeLLM(boom=True)
    assert rewrite_query("那要 Node 吗？", HISTORY, llm, CFG) == "那要 Node 吗？"


def test_empty_or_too_long_falls_back():
    assert rewrite_query("追问", HISTORY, FakeLLM("   "), CFG) == "追问"
    assert rewrite_query("追问", HISTORY, FakeLLM("很长" * 150), CFG) == "追问"


def test_history_window_is_limited():
    history = [{"question": f"旧问题{i}", "answer": ""} for i in range(6)]
    llm = FakeLLM("改写结果")
    rewrite_query("追问", history, llm, {"retrieval": {"rewrite_max_history": 2}})
    _, user = llm.calls[0]
    assert "旧问题4" in user and "旧问题5" in user
    assert "旧问题3" not in user
