"""生成层：强制引用 + 置信度兜底 + trace 落盘。

三条硬约束（面试重点）：
1. 只准依据资料作答，禁止模型引入外部知识；
2. 每个关键结论必须带 [编号] 引用，便于人工核验；
3. 检索最高余弦分数低于阈值时，不调模型直接拒答——这是误答率下降的主要来源。
"""
from __future__ import annotations

import json
import os
import re
import sys
import time

from openai import OpenAI

from .config import resolve
from .rewrite import rewrite_query

REFUSAL_TEXT = "根据现有资料无法回答这个问题。"

SYSTEM_PROMPT = """你是一个严格依据资料作答的企业知识助手。

规则：
1. 只能使用下面提供的资料回答，不得引入任何外部知识。
2. 回答中的每个关键结论后必须标注来源编号，格式如 [1]。
3. 如果资料不足以回答，必须只输出：根据现有资料无法回答这个问题。
4. 如果资料之间存在冲突，指出冲突并分别说明出处。
5. 用中文回答，分点简洁，不要复述以上规则。
"""


def build_context(chunks: list[dict]) -> str:
    blocks = []
    for i, c in enumerate(chunks, start=1):
        blocks.append(
            f"[{i}] 来源：{c['source']}｜章节：{c['title_path']}｜类型：{c['kind']}\n{c['text']}"
        )
    return "\n\n".join(blocks)


class LLMClient:
    def __init__(self, cfg: dict):
        api_key = cfg["llm"].get("api_key") or os.getenv("LLM_API_KEY", "")
        if not api_key:
            raise SystemExit("缺少 LLM_API_KEY，请复制 .env.example 为 .env 并填入密钥。")
        self.cfg = cfg
        self.client = OpenAI(
            api_key=api_key, base_url=cfg["llm"]["base_url"], timeout=60, max_retries=2
        )

    def chat(self, system: str, user: str) -> tuple[str, dict]:
        t0 = time.time()
        resp = self.client.chat.completions.create(
            model=self.cfg["llm"]["model"],
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=self.cfg["llm"].get("temperature", 0.0),
            max_tokens=self.cfg["llm"].get("max_tokens", 800),
        )
        usage = {
            "prompt_tokens": resp.usage.prompt_tokens,
            "completion_tokens": resp.usage.completion_tokens,
            "latency_ms": int((time.time() - t0) * 1000),
        }
        return (resp.choices[0].message.content or "").strip(), usage


def _write_trace(result: dict, cfg: dict) -> None:
    """trace 只用于复盘，写盘失败不该让用户拿不到已经生成的回答。

    因此只对 IO 类错误降级（告警后跳过），答案照常返回；其它异常仍然抛出，
    避免把真正的代码错误藏起来。
    """
    trace_dir = resolve(cfg["paths"]["trace_dir"])
    stamp = time.strftime("%Y%m%d-%H%M%S") + f"-{int(time.time() * 1000) % 1000:03d}"
    try:
        trace_dir.mkdir(parents=True, exist_ok=True)
        with open(trace_dir / f"{stamp}.json", "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
    except OSError as exc:
        print(f"[warn] trace 写入失败，已跳过（不影响回答）：{exc}", file=sys.stderr)


def answer(
    question: str,
    retriever,
    llm: LLMClient,
    cfg: dict,
    save_trace: bool = True,
    history: list[dict] | None = None,
) -> dict:
    t0 = time.time()

    # P4：多轮时先把追问改写成独立问题，只用于检索；回答仍按用户原话生成
    search_query = question
    rewritten: str | None = None
    if history and cfg.get("retrieval", {}).get("enable_rewrite"):
        rewritten = rewrite_query(question, history, llm, cfg)
        search_query = rewritten

    chunks = retriever.search(search_query)
    # 查询向量也花 token，拒答时同样产生了这笔成本，所以单独记账
    emb_tokens = int(getattr(retriever, "last_embedding_tokens", 0) or 0)
    best_vec = max((c["vector_score"] for c in chunks), default=0.0)
    min_score = cfg["retrieval"]["min_score"]

    if not chunks or best_vec < min_score:
        result = {
            "question": question,
            "rewritten_question": rewritten if rewritten and rewritten != question else None,
            "answer": REFUSAL_TEXT,
            "refused": True,
            "refuse_reason": f"best_vector_score={best_vec:.4f} < min_score={min_score}",
            "sources": [],
            "retrieved": [c["chunk_id"] for c in chunks],
            "usage": {},
            "embedding_tokens": emb_tokens,
            "total_latency_ms": int((time.time() - t0) * 1000),
        }
        if save_trace:
            _write_trace(result, cfg)
        return result

    text, usage = llm.chat(
        SYSTEM_PROMPT,
        f"资料：\n{build_context(chunks)}\n\n问题：{question}",
    )

    # 引用兜底：作答却一个 [n] 都没有时补一次强提醒；仍缺则如实记录，不伪造引用
    citation_retried = False
    if not text.startswith(REFUSAL_TEXT.rstrip("。")) and not re.search(r"\[\d+\]", text):
        citation_retried = True
        text2, usage2 = llm.chat(
            SYSTEM_PROMPT,
            f"资料：\n{build_context(chunks)}\n\n问题：{question}\n\n"
            "注意：你上一条回答没有标注任何来源。请重写：每个结论后必须标注资料编号（如 [1]）；"
            "如果资料确实不足，直接输出拒答句。",
        )
        text = text2
        usage = {
            "prompt_tokens": usage.get("prompt_tokens", 0) + usage2.get("prompt_tokens", 0),
            "completion_tokens": usage.get("completion_tokens", 0) + usage2.get("completion_tokens", 0),
            "latency_ms": usage.get("latency_ms", 0) + usage2.get("latency_ms", 0),
        }

    result = {
        "question": question,
        "rewritten_question": rewritten if rewritten and rewritten != question else None,
        "answer": text,
        "refused": text.startswith(REFUSAL_TEXT.rstrip("。")),
        "sources": [
            {
                "idx": i,
                "chunk_id": c["chunk_id"],
                "source": c["source"],
                "title_path": c["title_path"],
                "kind": c["kind"],
                "text": c["text"],
                "vector_score": c["vector_score"],
                "rrf_score": c["score"],
            }
            for i, c in enumerate(chunks, start=1)
        ],
        "retrieved": [c["chunk_id"] for c in chunks],
        "citation_retried": citation_retried,
        "usage": usage,
        "embedding_tokens": emb_tokens,
        "total_latency_ms": int((time.time() - t0) * 1000),
    }
    if save_trace:
        _write_trace(result, cfg)
    return result
