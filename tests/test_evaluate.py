"""评测口径单测：分母和口径最容易悄悄写错，用合成数据固定住。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.evaluate import _cost_of, _cost_tokens, _parse_json, _p95, run_eval, summarize  # noqa: E402


def _res(
    answer: str,
    sources: list[str],
    refused: bool = False,
    latency: int = 100,
    usage: dict | None = None,
) -> dict:
    return {
        "refused": refused,
        "answer": answer,
        "sources": [
            {"source": s, "title_path": f"{s} 的章节", "text": f"{s} 的正文"} for s in sources
        ],
        "total_latency_ms": latency,
        "usage": usage or {},
    }


def test_summarize_denominators_and_directions():
    rows = [
        {"id": "q1", "question": "问题1", "gold_sources": ["a.md"], "should_refuse": False},
        {"id": "q2", "question": "问题2", "gold_sources": ["c.md"], "should_refuse": False},
        {"id": "n1", "question": "问题3", "gold_sources": [], "should_refuse": True},
        {"id": "n2", "question": "问题4", "gold_sources": [], "should_refuse": True},
    ]
    results = [
        (rows[0], _res("结论一 [1][2]", ["a.md", "b.md"], latency=100)),
        (rows[1], _res("结论二 [1]", ["b.md"], latency=200)),
        (rows[2], _res("根据现有资料无法回答这个问题。", [], refused=True, latency=100)),
        (rows[3], _res("通用建议 [1]", ["b.md"], latency=300)),
    ]
    verdicts = {
        ("q1", 1): {"supported": True, "reason": ""},
        ("q1", 2): {"supported": True, "reason": ""},
        ("q2", 1): {"supported": False, "reason": "资料没给结论"},
        ("n2", 1): {"supported": False, "reason": "负样本不计入"},
    }

    metrics, details, records = summarize(rows, results, verdicts)

    assert metrics["样本数"] == 4
    assert metrics["正样本数"] == 2
    assert metrics["召回命中率"] == 0.5          # q1 命中 a.md，q2 没命中 c.md
    assert metrics["假拒答率"] == 0.0
    assert metrics["引用条数"] == 3              # 负样本的 [1] 不计入
    assert metrics["引用支撑率"] == 0.6667       # 2/3
    assert metrics["引用可追溯率"] == 0.5        # q1 全支撑，q2 不支撑
    assert metrics["无引用作答率"] == 0.0        # 两道正样本都带了引用
    assert metrics["负样本数"] == 2
    assert metrics["拒答正确率"] == 0.5          # n1 拒了，n2 误答
    assert metrics["误答率"] == 0.5
    assert metrics["P95延迟ms"] == 300
    assert len(details) == 4 and details[1]["retrieval_hit"] is False
    assert {r["id"] for r in records} == {"q1", "q2"}


def test_answer_without_citation_is_counted():
    """作答但一条引用都没有，必须单独统计，不能被引用指标静默放过。"""
    rows = [{"id": "q1", "question": "问题", "gold_sources": ["a.md"], "should_refuse": False}]
    results = [(rows[0], _res("通用建议，没有出处。", ["a.md"]))]
    metrics, details, _ = summarize(rows, results, {})
    assert metrics["无引用作答率"] == 1.0
    assert details[0]["marks"] == "-"
    assert metrics["引用可追溯率"] is None  # 没有任何可判定的引用


def test_summarize_missing_verdict_counts_as_unsupported():
    rows = [{"id": "q1", "question": "q", "gold_sources": ["a.md"], "should_refuse": False}]
    results = [(rows[0], _res("结论 [1]", ["a.md"]))]
    metrics, _, _ = summarize(rows, results, verdicts={})
    assert metrics["引用支撑率"] == 0.0
    assert metrics["引用可追溯率"] == 0.0


def test_summarize_ignores_out_of_range_citation():
    rows = [{"id": "q1", "question": "q", "gold_sources": ["a.md"], "should_refuse": False}]
    results = [(rows[0], _res("结论 [1] 和 [9]", ["a.md"]))]
    metrics, _, _ = summarize(rows, results, {("q1", 1): {"supported": True}})
    assert metrics["引用条数"] == 1


def test_p95_edges():
    assert _p95([]) == 0
    assert _p95([42]) == 42
    assert _p95([100, 100, 200, 300]) == 300


def test_cost_of_uses_per_1m_price_and_refuses_missing_price():
    assert _cost_of(1000, 500, 1.0, 2.0) == pytest.approx(0.001 + 0.001)
    assert _cost_of(1000, 500, None, 2.0) is None, "单价缺失时不能算成 0 元"


def test_cost_tokens_embedding():
    assert _cost_tokens(1_000_000, 0.5) == pytest.approx(0.5)
    assert _cost_tokens(100, None) == 0.0


def test_summarize_accumulates_generation_tokens_only_for_answered():
    rows = [
        {"id": "q1", "question": "q1", "gold_sources": ["a.md"], "should_refuse": False},
        {"id": "q2", "question": "q2", "gold_sources": ["a.md"], "should_refuse": False},
        {"id": "n1", "question": "n1", "gold_sources": [], "should_refuse": True},
    ]
    r1 = _res("结论 [1]", ["a.md"], usage={"prompt_tokens": 600, "completion_tokens": 50})
    r1["embedding_tokens"] = 30
    r2 = _res("结论 [1]", ["a.md"], usage={"prompt_tokens": 800, "completion_tokens": 150})
    r2["embedding_tokens"] = 28
    r3 = _res("根据现有资料无法回答这个问题。", [], refused=True)
    r3["embedding_tokens"] = 26
    metrics, details, _ = summarize(rows, [(rows[0], r1), (rows[1], r2), (rows[2], r3)], {})
    assert metrics["生成题数"] == 2
    assert metrics["生成prompt_tokens"] == 1400
    assert metrics["生成completion_tokens"] == 200
    assert metrics["平均单次问答tokens"] == 800          # 1600 / 2
    assert metrics["查询embedding_tokens"] == 84          # 拒答题也做了查询向量
    assert details[2]["prompt_tokens"] == 0


def test_parse_json_handles_fence_and_noise():
    assert _parse_json('```json\n{"supported": true, "reason": "ok"}\n```')["supported"] is True
    assert _parse_json('解释一下 {"supported": false, "reason": "缺依据"} 完')["supported"] is False
    assert _parse_json("不是 JSON")["supported"] is False


def test_run_eval_passes_history_and_writes_given_paths(monkeypatch, tmp_path):
    rows = [
        {
            "id": "m01",
            "question": "追问",
            "history": [{"question": "前一轮问题", "answer": "前一轮回答"}],
            "gold_sources": ["a.md"],
            "should_refuse": False,
        },
        {"id": "m02", "question": "单轮", "gold_sources": ["a.md"], "should_refuse": False},
    ]
    golden = tmp_path / "g.jsonl"
    golden.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8"
    )

    seen: list[tuple[str, list | None]] = []

    def fake_answer(question, retriever, llm, cfg, save_trace=True, history=None):
        seen.append((question, history))
        return {
            "refused": True,
            "answer": "根据现有资料无法回答这个问题。",
            "sources": [],
            "retrieved": [],
            "usage": {},
            "total_latency_ms": 1,
        }

    monkeypatch.setattr("src.generate.answer", fake_answer)
    metrics = run_eval(
        {"retrieval": {"min_score": 0.3}},
        object(),
        object(),
        golden=str(golden),
        report_path=str(tmp_path / "report.md"),
        details_path=str(tmp_path / "details.json"),
    )

    assert seen[0][1] == [{"question": "前一轮问题", "answer": "前一轮回答"}], "history 应透传给 answer"
    assert seen[1][1] is None, "单轮样本不应带 history"
    assert (tmp_path / "report.md").exists()
    assert json.loads((tmp_path / "details.json").read_text(encoding="utf-8")) == []
    assert metrics["假拒答率"] == 1.0
