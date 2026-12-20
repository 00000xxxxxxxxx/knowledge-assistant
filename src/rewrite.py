"""多轮查询重写（P4）：把依赖上下文的追问改写成可独立检索的问题。

设计取舍（面试可讲）：
- 只改检索用的 query，回答仍按用户原话生成，避免改写偏差直接污染答案；
- 不做指代消解的专用模型，直接用同一个生成模型，少一个依赖；
- 任何异常/空结果/超长输出都回退原问题——改写失败最多是检索效果差一点，
  不能让它把整条链路弄挂；
- 默认关闭：没有评测数据前不改默认行为。
"""
from __future__ import annotations

REWRITE_PROMPT = """你负责把多轮对话中的最新提问改写成不依赖上下文、可以独立检索的问题。
规则：
1. 只输出改写后的问题本身，不要解释、不要加引号或前缀；
2. 保留原问题里的专有名词、版本号、代码标识符，不要替换成同义词；
3. 如果最新提问已经可以独立理解，原样输出；
4. 如果最新提问不是问题（例如"谢谢""好的"），原样输出。"""


def rewrite_query(question: str, history: list[dict], llm, cfg: dict) -> str:
    if not history:
        return question
    max_turns = int(cfg.get("retrieval", {}).get("rewrite_max_history", 5))
    lines: list[str] = []
    for item in history[-max_turns:]:
        q = (item.get("question") or "").strip()
        a = (item.get("answer") or "").strip()
        if q:
            lines.append(f"用户：{q}")
        if a:
            lines.append(f"助手：{a[:120]}")
    if not lines:
        return question

    user = "\n".join(lines) + f"\n\n最新提问：{question}"
    try:
        text, _ = llm.chat(REWRITE_PROMPT, user)
    except Exception:
        return question

    text = (text or "").strip().strip("\"“”'‘’").strip()
    if not text or len(text) > 200:
        return question
    return text
