"""CI 门禁：把当前指标与基线比对，低于阈值直接失败。

为什么需要门禁：RAG 的改动（切分、配额、prompt）经常"修一题坏一片"，
只看单题或单轮数字无法判断回归。把指标固化成基线 + 容差，改动才有对照。

两种用法：
  python scripts/ci_gate.py                          # 检索指标，几十秒，PR 上用
  python scripts/ci_gate.py --report eval_report.md  # 端到端指标，nightly 用

退出码：0 通过；1 有指标跌破阈值（并打印是哪几项）。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

# 误答率、假拒答率、无引用作答率、延迟越低越好，其余越高越好
LOWER_IS_BETTER = {"误答率", "假拒答率", "无引用作答率", "P95延迟ms"}


def _load_baseline() -> dict:
    return json.loads((ROOT / "ci_baseline.json").read_text(encoding="utf-8"))


def parse_eval_report(path: Path) -> dict[str, float]:
    """从 eval_report.md 的指标表里抽出 key -> value。"""
    metrics: dict[str, float] = {}
    row_re = re.compile(r"^\|\s*([^|]+?)\s*\|\s*([\d.]+)\s*\|\s*$")
    for line in path.read_text(encoding="utf-8").splitlines():
        m = row_re.match(line)
        if not m:
            continue
        key, value = m.group(1), m.group(2)
        if key in {"样本数", "正样本数", "负样本数", "引用条数"}:
            continue
        try:
            metrics[key] = float(value)
        except ValueError:
            continue
    return metrics


def check(metrics: dict[str, float], baseline: dict, tol: float) -> list[dict]:
    """逐项比对，返回每项的结果行。"""
    results = []
    for name, base in baseline.items():
        if name not in metrics:
            continue
        cur = metrics[name]
        if name in LOWER_IS_BETTER:
            limit = base + tol
            ok = cur <= limit
        else:
            limit = base - tol
            ok = cur >= limit
        results.append(
            {"指标": name, "基线": base, "当前": cur, "阈值": round(limit, 3), "结果": "PASS" if ok else "FAIL"}
        )
    return results


def print_results(title: str, results: list[dict]) -> bool:
    print(f"\n== {title} ==")
    if not results:
        print("没有找到可比对的指标，请检查基线或报告。")
        return False
    print(f"{'指标':<12}{'基线':>10}{'当前':>10}{'阈值':>10}   结果")
    for r in results:
        print(f"{r['指标']:<12}{r['基线']:>10.3f}{r['当前']:>10.3f}{r['阈值']:>10.3f}   {r['结果']}")
    return all(r["结果"] == "PASS" for r in results)


def run_retrieval_gate() -> bool:
    from src.config import load_config
    from compare_retrieval import compute

    cfg = load_config()
    meta = compute(cfg)
    default_row = meta["rows"][3]  # RRF + 每文档配额，即线上默认
    metrics = {k: default_row[k] for k in ("文档命中@1", "文档命中@5", "片段命中@5", "MRR@5")}
    base = _load_baseline()
    print(f"语料 {meta['chunk_total']} chunk，正样本 {meta['pos_n']} 条，片段分母 {meta['chunk_n']} 条")
    return print_results("检索指标（默认配置）", check(metrics, base["retrieval"], base["tolerance"]["retrieval"]))


def run_e2e_gate(report: Path) -> bool:
    if not report.exists():
        print(f"找不到评测报告：{report}")
        return False
    metrics = parse_eval_report(report)
    base = _load_baseline()
    # 延迟受免费额度长尾影响，波动太大，不进门禁
    e2e_base = {k: v for k, v in base["end_to_end"].items() if k != "P95延迟ms"}
    return print_results(
        "端到端指标（金标集）", check(metrics, e2e_base, base["tolerance"]["end_to_end"])
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="指标门禁")
    parser.add_argument("--report", help="eval_report.md 路径；缺省则只跑检索门禁")
    args = parser.parse_args()

    ok = run_e2e_gate(Path(args.report)) if args.report else run_retrieval_gate()
    if ok:
        print("\n门禁通过。")
        sys.exit(0)
    print("\n门禁失败：有指标跌破基线容差，请检查本次改动。")
    sys.exit(1)


if __name__ == "__main__":
    main()
