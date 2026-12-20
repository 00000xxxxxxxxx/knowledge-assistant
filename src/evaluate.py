"""评测层：跑金标集，产出指标与报告。

指标定义（面试必须能说清）：
- 召回命中率：gold_sources 是否出现在本次检索到的来源中（只衡量检索，不衡量生成）。
- 引用支撑率：逐条核对每个 [n]——被引片段是否真的给出了该结论所需信息。由判定器判，
  衡量"引用了但引错"的问题，不再要求引用必须落在标注来源集合内。
- 引用可追溯率：一条回答的全部引用都被判定为支撑，才算这条可追溯。
- 拒答正确率 / 误答率：针对 should_refuse=true 的负样本，衡量兜底策略是否有效。
- 假拒答率：可答题被误判为"资料不足"的比例。

判定器仍是模型，属于自动近似；报告必须保留明细，交付前人工抽检至少 20 条。
"""
from __future__ import annotations

import json
import re
import time
from concurrent.futures import ThreadPoolExecutor

from .config import resolve

CITATION_RE = re.compile(r"\[(\d+)\]")

JUDGE_PROMPT = """你是知识库问答的质检员。给你三样东西：用户问题、模型回答（含 [n] 引用标记）、被引用的一段资料。

只判断一件事：这段资料是否真的支撑了回答中引用它的内容。

判定标准（严格）：
- 资料只是主题相关、只出现关键词，但回答所需的关键信息在资料里找不到 —— false。
- 资料确实给出了回答所需的关键信息（允许合理的归纳表述）—— true。
- 回答在引用处出现了资料里没有的编造或与资料矛盾的结论 —— false。

只输出 JSON，不要解释：{"supported": true 或 false, "reason": "不超过 25 字"}"""


def _parse_json(text: str) -> dict:
    t = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
    m = re.search(r"\{.*\}", t, flags=re.DOTALL)
    return json.loads(m.group(0)) if m else {"supported": False, "reason": "解析失败"}


def _p95(values: list[int]) -> int:
    if not values:
        return 0
    values = sorted(values)
    idx = max(0, min(len(values) - 1, int(round(0.95 * len(values))) - 1))
    return values[idx]


def _judge_citation(llm, question: str, answer: str, chunk: dict) -> tuple[dict, dict]:
    user = (
        f"问题：{question}\n\n"
        f"回答：\n{answer}\n\n"
        f"被引用资料（[{chunk['idx']}] {chunk['source']}｜{chunk['title_path']}）：\n{chunk['text'][:1200]}"
    )
    try:
        text, usage = llm.chat(JUDGE_PROMPT, user)
        return _parse_json(text), usage
    except Exception as e:  # noqa: BLE001
        return {"supported": False, "reason": f"判定异常：{str(e)[:20]}"}, {}


def _cost_of(prompt_tokens: int, completion_tokens: int, prompt_per_1m, completion_per_1m):
    """按「元/百万 tokens」算成本；单价未配置时返回 None，绝不拿 0 冒充免费。"""
    if prompt_per_1m is None or completion_per_1m is None:
        return None
    return (
        prompt_tokens / 1_000_000 * float(prompt_per_1m)
        + completion_tokens / 1_000_000 * float(completion_per_1m)
    )


def _cost_tokens(tokens: int, price_per_1m) -> float:
    """单一价格的 token 成本（如 embedding）。"""
    return 0.0 if price_per_1m is None else tokens / 1_000_000 * float(price_per_1m)



def summarize(rows: list[dict], results: list[tuple[dict, dict]], verdicts: dict) -> tuple[dict, list[dict], list[dict]]:
    """把 (金标, 回答, 判定) 汇总成指标、明细和引用记录。

    单独抽出来是为了可测：分母口径最容易写错——召回/假拒答只算正样本，
    拒答/误答只算负样本，负样本被误答时产生的引用不计入引用质量。
    verdicts 的 key 是 (题目 id, 引用序号)。
    """
    recall_total = recall_hit = false_refuse = 0
    refuse_total = refuse_correct = false_answer = 0
    cite_total = cite_supported = 0
    traceable_rows = rows_with_citations = 0
    answer_rows = no_citation_answers = 0
    gen_calls = gen_prompt = gen_completion = gen_retried = 0
    emb_tokens = 0
    details: list[dict] = []
    citation_records: list[dict] = []

    for row, res in results:
        # 阈值直接拒答的题不调模型、没有 usage；模型侧拒答（读到资料后仍答不了）
        # 同样产生了 token，和作答一样计入成本
        usage = res.get("usage") or {}
        emb_tokens += int(res.get("embedding_tokens", 0) or 0)
        if usage:
            gen_calls += 1
            gen_prompt += int(usage.get("prompt_tokens", 0))
            gen_completion += int(usage.get("completion_tokens", 0))
            gen_retried += int(bool(res.get("citation_retried")))
        gold = set(row.get("gold_sources", []))
        retrieved_sources = {s["source"] for s in res["sources"]}
        if gold:
            recall_total += 1
            recall_hit += int(bool(gold & retrieved_sources))
            false_refuse += int(res["refused"])
        if row.get("should_refuse"):
            refuse_total += 1
            refuse_correct += int(res["refused"])
            false_answer += int(not res["refused"])

        cited_idx = sorted({int(x) for x in CITATION_RE.findall(res["answer"])})
        cited_idx = [n for n in cited_idx if 1 <= n <= len(res["sources"])]
        # 单独统计「作答但没有任何引用」的题，避免这类回答在引用指标里被静默放过
        if gold and not res["refused"]:
            answer_rows += 1
            if not cited_idx:
                no_citation_answers += 1
        marks = []
        if cited_idx and not row.get("should_refuse"):
            rows_with_citations += 1
            ok_all = True
            for n in cited_idx:
                v = verdicts.get((row["id"], n), {"supported": False, "reason": "未判定"})
                cite_total += 1
                cite_supported += int(bool(v["supported"]))
                ok_all &= bool(v["supported"])
                marks.append(f"[{n}]{'✓' if v['supported'] else '✗'}")
                chunk = res["sources"][n - 1]
                citation_records.append(
                    {
                        "id": row["id"],
                        "idx": n,
                        "question": row["question"],
                        "answer": res["answer"],
                        "source": chunk["source"],
                        "title_path": chunk["title_path"],
                        "chunk_text": chunk["text"],
                        "judge_supported": bool(v["supported"]),
                        "judge_reason": v.get("reason", ""),
                    }
                )
            traceable_rows += int(ok_all)

        details.append(
            {
                "id": row["id"],
                "question": row["question"],
                "refused": res["refused"],
                "retrieval_hit": bool(gold & retrieved_sources) if gold else None,
                "cited": ",".join(sorted({res["sources"][n - 1]["source"] for n in cited_idx})) or "-",
                "marks": " ".join(marks) or "-",
                "latency_ms": res["total_latency_ms"],
                "prompt_tokens": int(usage.get("prompt_tokens", 0)),
                "completion_tokens": int(usage.get("completion_tokens", 0)),
            }
        )

    metrics = {
        "样本数": len(rows),
        "正样本数": recall_total,
        "召回命中率": round(recall_hit / recall_total, 4) if recall_total else None,
        "假拒答率": round(false_refuse / recall_total, 4) if recall_total else None,
        "引用条数": cite_total,
        "引用支撑率": round(cite_supported / cite_total, 4) if cite_total else None,
        "引用可追溯率": round(traceable_rows / rows_with_citations, 4) if rows_with_citations else None,
        "无引用作答率": round(no_citation_answers / answer_rows, 4) if answer_rows else None,
        "负样本数": refuse_total,
        "拒答正确率": round(refuse_correct / refuse_total, 4) if refuse_total else None,
        "误答率": round(false_answer / refuse_total, 4) if refuse_total else None,
        "P95延迟ms": _p95([res["total_latency_ms"] for _, res in results]),
        # 成本口径：只统计真的调了生成模型的题，拒答题没有生成成本
        "生成题数": gen_calls,
        "生成prompt_tokens": gen_prompt,
        "生成completion_tokens": gen_completion,
        "平均单次问答tokens": (
            round((gen_prompt + gen_completion) / gen_calls) if gen_calls else None
        ),
        "引用兜底重写题数": gen_retried,
        "查询embedding_tokens": emb_tokens,
    }
    return metrics, details, citation_records


def run_eval(
    cfg: dict,
    retriever,
    llm,
    golden: str = "golden.jsonl",
    report_path: str = "eval_report.md",
    details_path: str = "eval_details.json",
) -> dict:
    """跑金标集。golden 可换成多轮样本文件（行内带 history 字段）。"""
    from .generate import answer

    path = resolve(golden)
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

    total = len(rows)
    results: list[tuple[dict, dict]] = []

    # 第一段：逐题检索 + 生成（必须串行，避免触发限流）
    for i, row in enumerate(rows, start=1):
        res = answer(
            row["question"],
            retriever,
            llm,
            cfg,
            save_trace=False,
            history=row.get("history"),
        )
        results.append((row, res))
        print(f"  [{i}/{total}] {row['id']} 拒答={res['refused']} {res['total_latency_ms']}ms")

    # 第二段：并发判定每个引用是否被被引片段支撑
    # 只在正样本上统计引用质量：负样本本就该拒答，其误答产生的引用会污染指标
    jobs = []
    for row, res in results:
        if res["refused"] or row.get("should_refuse"):
            continue
        for n in sorted({int(x) for x in CITATION_RE.findall(res["answer"])}):
            if 1 <= n <= len(res["sources"]):
                jobs.append((row, res["answer"], n, res["sources"][n - 1]))
    print(f"\n判定引用 {len(jobs)} 条…")

    verdicts: dict[tuple[str, int], dict] = {}
    judge_prompt = judge_completion = 0
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = {
            (row["id"], n): ex.submit(_judge_citation, llm, row["question"], ans, chunk)
            for row, ans, n, chunk in jobs
        }
        for key, fut in futs.items():
            verdicts[key], u = fut.result()
            judge_prompt += int(u.get("prompt_tokens", 0))
            judge_completion += int(u.get("completion_tokens", 0))

    metrics, details, citation_records = summarize(rows, results, verdicts)

    # 成本：单价来自 config.yaml 的 cost 段（元/百万 tokens），未配置就只报 token，
    # 不拿 0 冒充「免费」，也不凭记忆写服务商价格。
    cost_cfg = cfg.get("cost") or {}
    gen_cost = _cost_of(
        metrics["生成prompt_tokens"],
        metrics["生成completion_tokens"],
        cost_cfg.get("prompt_per_1m"),
        cost_cfg.get("completion_per_1m"),
    )
    judge_cost = _cost_of(
        judge_prompt, judge_completion, cost_cfg.get("prompt_per_1m"), cost_cfg.get("completion_per_1m")
    )
    emb_cost = _cost_tokens(metrics["查询embedding_tokens"], cost_cfg.get("embedding_per_1m"))
    per_q_cost = (gen_cost + emb_cost) / len(rows) if gen_cost is not None else None

    lines = [
        "# 评测报告",
        "",
        f"> 生成时间：{time.strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        "| 指标 | 值 |",
        "|---|---|",
    ]
    for k, v in metrics.items():
        lines.append(f"| {k} | {v} |")

    lines += [
        "",
        "## 成本",
        "",
        "| 项 | 值 |",
        "|---|---|",
        f"| 生成 prompt / completion tokens | {metrics['生成prompt_tokens']} / {metrics['生成completion_tokens']} |",
        f"| 查询 embedding tokens | {metrics['查询embedding_tokens']} |",
        f"| 判定器 prompt / completion tokens | {judge_prompt} / {judge_completion} |",
        f"| 平均单次问答 tokens（生成） | {metrics['平均单次问答tokens']} |",
    ]
    if gen_cost is None:
        lines.append("| 成本 | 未配置单价（config.yaml `cost` 段），本次只统计 token |")
    else:
        lines += [
            f"| 单次问答成本 | ¥{per_q_cost:.6f}（{len(rows)} 道均摊，含查询 embedding） |",
            f"| 本次评测总成本 | ¥{gen_cost + emb_cost + judge_cost:.4f}（含判定器 ¥{judge_cost:.4f}） |",
        ]
    lines += [
        "",
        "> 口径：阈值直接拒答的题不调模型、不产生生成成本；模型侧拒答与作答一样计入 token；"
        "每次检索的 query embedding 都算；引用兜底重写算同一次问答里的额外调用。"
        "建索引时对全量语料做的那次 embedding 是一次性成本，不在本表内。",
        "",
        "## 明细",
        "",
        "| id | 问题 | 拒答 | 召回命中 | 引用来源 | 引用支撑 | 耗时ms | tokens |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for d in details:
        lines.append(
            f"| {d['id']} | {d['question']} | {d['refused']} | {d['retrieval_hit']} | "
            f"{d['cited']} | {d['marks']} | {d['latency_ms']} | "
            f"{d['prompt_tokens'] + d['completion_tokens']} |"
        )

    report = resolve(report_path)
    report.write_text("\n".join(lines), encoding="utf-8")

    # 明细落盘：供人工抽检验证判定器，避免每次抽检都要重跑评测
    details_out = resolve(details_path)
    details_out.write_text(
        json.dumps(citation_records, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print("\n".join(lines[:18]))
    print(f"\n完整报告已写入 {report}")
    print(f"引用明细已写入 {details_out}")
    return metrics
