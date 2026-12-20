"""CI 门禁的单测：报告解析与阈值方向。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from ci_gate import check, parse_eval_report  # noqa: E402

REPORT = """# 评测报告

| 指标 | 值 |
|---|---|
| 样本数 | 107 |
| 正样本数 | 77 |
| 召回命中率 | 1.0 |
| 假拒答率 | 0.026 |
| 引用条数 | 170 |
| 引用支撑率 | 0.96 |
| 引用可追溯率 | 0.907 |
| 拒答正确率 | 1.0 |
| 误答率 | 0.0 |
| P95延迟ms | 13527 |
"""


def test_parse_eval_report_skips_counts(tmp_path):
    path = tmp_path / "eval_report.md"
    path.write_text(REPORT, encoding="utf-8")
    metrics = parse_eval_report(path)
    assert metrics["引用支撑率"] == 0.96
    assert metrics["P95延迟ms"] == 13527
    assert "样本数" not in metrics and "引用条数" not in metrics


def test_check_higher_is_better():
    baseline = {"引用支撑率": 0.96}
    assert check({"引用支撑率": 0.95}, baseline, tol=0.03)[0]["结果"] == "PASS"
    assert check({"引用支撑率": 0.90}, baseline, tol=0.03)[0]["结果"] == "FAIL"


def test_check_lower_is_better():
    baseline = {"误答率": 0.033}
    assert check({"误答率": 0.02}, baseline, tol=0.03)[0]["结果"] == "PASS"
    assert check({"误答率": 0.10}, baseline, tol=0.03)[0]["结果"] == "FAIL"


def test_check_skips_unknown_metric():
    assert check({"不存在的指标": 1.0}, {"引用支撑率": 0.96}, tol=0.03) == []
