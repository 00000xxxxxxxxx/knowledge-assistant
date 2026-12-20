"""生成金标候选集：LLM 出题 + 人工审核，不直接覆盖 golden.jsonl。

为什么不能直接让模型出题就用（面试可讲）：
- 模型容易照抄原文措辞，问题与文档高度重合，召回率会虚高；
- 模型自己出的题自己答，存在同源偏差，必须人工抽检剔除「送分题」；
- 所以本脚本只产出候选，并附上片段原文供人工比对，审核通过后再替换 golden.jsonl。

用法：
    python scripts/gen_golden.py                 # 40 条正样本 + 15 条负样本
    python scripts/gen_golden.py --n-pos 30 --workers 4
    python scripts/gen_golden.py --n-pos 45      # 扩标注：自动跳过 golden.jsonl 已覆盖的章节
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.config import load_config, resolve  # noqa: E402
from src.generate import LLMClient  # noqa: E402

POSITIVE_PROMPT = """你是企业知识库评测集的出题人。下面是一段 Vue 3 中文官方文档的片段。

要求：
1. 出 1 个真实用户会问的问题，答案必须能完全由该片段回答。
2. 用用户的口语提问，禁止照抄片段里的整句或长句，避免和原文措辞高度重合。
3. 如果片段主要是代码，问题应聚焦这段代码演示的用法、效果或参数含义。
4. 问题要具体到能区分本片段和其他章节（避免「Vue 是什么」这种全局问题）。
5. expected_keywords 给 2-4 个答案中必须出现的原文关键词，用于人工核验。
6. 只问 Vue 技术本身。禁止问文档排版、章节归属、页面样式（字号/颜色/间距）、演练场入口、横幅链接这类元信息。

只输出 JSON，不要解释：
{"question": "...", "expected_keywords": ["...", "..."]}
"""

# 负样本：文档里确实没有答案。手写而非模型生成，避免模型编出「文档里其实有答案」的题。
# 三类：商业信息 / 文档未覆盖的外部细节 / 必须看用户自己代码才能定位的问题。
NEGATIVE_QUESTIONS = [
    "Vue 3 官方付费技术支持的年费是多少？",
    "Vue 核心团队目前有多少人，分别负责哪部分？",
    "Vue 3 在 IE11 上的官方兼容补丁在哪里下载？",
    "Vue 3 的 2027 年路线图里规划了哪些新特性？",
    "Vue 官方招聘前端工程师的面试流程是怎样的？",
    "想商用 Vue 的商标，授权怎么申请、要多少钱？",
    "Vue 3 对国内某云厂商的赞助金额是多少？",
    "Vue 3 是否提供官方 SLA 可用性承诺？",
    "用 Vue 3 做后台管理系统，应该选 Element Plus 还是 Ant Design Vue？",
    "Vue 3 官方文档中文翻译的稿费标准是多少？",
    "Vue 3 源码里 reactivity 模块的作者是谁，一共多少行代码？",
    "我们公司内部的前端代码规范应该怎么制定？",
    "用 Vue 3 开发的项目如何申请软件著作权？",
    "我司使用 Vue 3 需要向法务提交哪些合规材料？",
    "我今天下午的构建一直报错，是 Vue 的 bug 吗？",
    # 第二批：扩充负样本到 30 条，覆盖商业、组织、社区运营等文档不涉及的维度
    "Vue 3 官方周边商店的 T 恤多少钱一件？",
    "Vue 核心团队在哪个城市办公？",
    "Vue 3 的官方微博账号是什么？",
    "Vue 3 是否有面向企业的官方认证考试？考试费用多少？",
    "Vue 3 的漏洞赏金计划单笔奖金上限是多少？",
    "VueConf 2026 的门票价格和报名入口在哪里？",
    "Vue 3 官方合作伙伴计划的申请条件是什么？",
    "Vue 3 的季度财报在哪里可以下载？",
    "我们公司想采购 Vue 3 的商业授权，合同模板由谁提供？",
    "Vue 3 官方文档的排版用的是哪套设计规范？",
    "Vue 3 核心团队下一次线上答疑的时间是什么时候？",
    "Vue 3 的 Discord 服务器目前有多少成员？",
    "用 Vue 3 开发的项目能申请政府的高新技术补贴吗？",
    "Vue 3 的官方培训讲师认证怎么报名？",
    "Vue 3 社区贡献者排行榜上目前第一名是谁？",
]


# 模型偶尔会出「元信息题」：问文档章节归属、演练场入口、页面字号颜色。
# 这类题不考检索质量，直接丢掉，否则召回率会被撑高。
BAD_RE = re.compile(
    r"大章节|小节|归在|归于|归属|字号|字重|字体大小|间距|横幅|banner"
    r"|演练场(的)?(入口|在哪)"
    r"|文档(里|中).{0,10}(示例|入口|链接|提供|放在)"
)


def is_bad_question(q: str) -> bool:
    return bool(BAD_RE.search(q))


def load_covered(golden_path: Path, cand_path: Path) -> tuple[set[tuple[str, str]], set[str]]:
    """找出已被现有金标占用的（文档, 章节）与问题，避免扩标注时出重复题。

    golden.jsonl 的新条目保留了 _title_path；早期条目没有，只能回退到候选文件
    反查章节（候选文件被新一轮覆盖后，早期条目退化为仅按问题原文去重）。
    """
    if not golden_path.exists():
        return set(), set()
    golden = [json.loads(l) for l in golden_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    questions = {r["question"] for r in golden}
    sections: set[tuple[str, str]] = set()
    for r in golden:
        if r.get("_title_path") and r.get("gold_sources"):
            sections.add((r["gold_sources"][0], r["_title_path"]))
    missing = {r["question"] for r in golden if not r.get("_title_path")}
    if cand_path.exists() and missing:
        for line in cand_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            if r["question"] in missing and r.get("gold_sources"):
                sections.add((r["gold_sources"][0], r.get("_title_path", "")))
    return sections, questions


def pick_chunks(
    chunks: list[dict],
    kind: str,
    n: int,
    rng: random.Random,
    covered: set[tuple[str, str]] | None = None,
) -> list[dict]:
    """分层抽样：同一章节只取一条，避免出一堆同义题；跳过已被金标覆盖的章节。"""
    covered = covered or set()
    cands = [
        c
        for c in chunks
        if c["kind"] == kind
        and len(c["text"]) >= 300
        and c["source"].startswith("vue-")
        and (c["source"], c["title_path"]) not in covered
    ]
    best: dict[tuple[str, str], dict] = {}
    for c in cands:
        key = (c["source"], c["title_path"])
        if key not in best or len(c["text"]) > len(best[key]["text"]):
            best[key] = c
    pool = list(best.values())
    rng.shuffle(pool)
    return pool[:n]


def parse_json(text: str) -> dict:
    text = text.strip()
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.MULTILINE).strip()
    m = re.search(r"\{.*\}", text, flags=re.DOTALL)
    if not m:
        raise ValueError(f"未找到 JSON：{text[:120]}")
    return json.loads(m.group(0))


def make_positive(chunk: dict, llm: LLMClient, retries: int = 2) -> dict:
    user = (
        f"文档：{chunk['source']}\n"
        f"章节：{chunk['title_path']}\n"
        f"类型：{chunk['kind']}\n\n"
        f"片段：\n{chunk['text'][:1200]}"
    )
    last_err: Exception | None = None
    for i in range(retries + 1):
        try:
            text, _ = llm.chat(POSITIVE_PROMPT, user)
            data = parse_json(text)
            q = str(data["question"]).strip()
            if not q:
                raise ValueError("空问题")
            return {
                "question": q,
                "gold_sources": [chunk["source"]],
                "should_refuse": False,
                "expected_keywords": [str(k).strip() for k in data.get("expected_keywords", [])][:4],
                "_chunk_id": chunk["chunk_id"],
                "_title_path": chunk["title_path"],
                "_kind": chunk["kind"],
                "_excerpt": chunk["text"][:240].replace("\n", " "),
            }
        except Exception as e:  # noqa: BLE001
            last_err = e
            time.sleep(1.5 * (i + 1))
    raise RuntimeError(f"{chunk['chunk_id']} 出题失败：{last_err}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-pos", type=int, default=40)
    ap.add_argument("--n-neg", type=int, default=15)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    cfg = load_config()
    parsed = resolve(cfg["corpus"]["parsed_dir"]) / "chunks.jsonl"
    chunks = [json.loads(line) for line in parsed.read_text(encoding="utf-8").splitlines() if line.strip()]

    rng = random.Random(args.seed)
    covered, existing_questions = load_covered(
        ROOT / "golden.jsonl", ROOT / "golden_candidates.jsonl"
    )
    print(f"已有金标覆盖 {len(covered)} 个章节，本次跳过这些章节")
    n_text = int(round(args.n_pos * 0.75))
    n_code = max(1, args.n_pos - n_text - 3)
    # 多抽一些，过滤掉废题后仍有足够数量
    sampled = (
        pick_chunks(chunks, "text", int(n_text * 1.7), rng, covered)
        + pick_chunks(chunks, "table", 3, rng, covered)
        + pick_chunks(chunks, "code", int(n_code * 1.7), rng, covered)
    )
    print(f"抽样 {len(sampled)} 个片段（text/table/code），开始调用模型出题…")

    llm = LLMClient(cfg)
    good: dict[str, list[dict]] = {"text": [], "table": [], "code": []}
    rejected = 0
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(make_positive, c, llm): c for c in sampled}
        for i, fut in enumerate(as_completed(futs), start=1):
            try:
                row = fut.result()
                if is_bad_question(row["question"]):
                    rejected += 1
                    print(f"  [废题丢弃] {row['question'][:40]}")
                else:
                    good[row["_kind"]].append(row)
            except Exception as e:  # noqa: BLE001
                print(f"  [跳过] {e}")
            if i % 10 == 0 or i == len(futs):
                print(f"  进度 {i}/{len(futs)}")

    # 按 text 75% / code 20% / table 剩余 的比例取用，不足则用其他类型补
    quota = {"text": n_text, "code": n_code, "table": 3}
    picked: list[dict] = []
    for kind in ("text", "code", "table"):
        picked.extend(good[kind][: quota[kind]])
    for kind in ("text", "code", "table"):
        if len(picked) >= args.n_pos:
            break
        picked.extend(good[kind][quota[kind] :])
    picked = picked[: args.n_pos]

    rows = picked
    rows.sort(key=lambda r: (r["gold_sources"][0], r["question"]))
    for i, r in enumerate(rows, start=1):
        r["id"] = f"p{i:02d}"

    negs = [q for q in NEGATIVE_QUESTIONS if q not in existing_questions][: args.n_neg]
    for i, q in enumerate(negs, start=1):
        rows.append(
            {
                "id": f"n{i:02d}",
                "question": q,
                "gold_sources": [],
                "should_refuse": True,
                "expected_keywords": [],
                "_chunk_id": "",
                "_title_path": "",
                "_kind": "negative",
                "_excerpt": "负样本：文档中无答案",
            }
        )

    out = ROOT / "golden_candidates.jsonl"
    with open(out, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    review = ROOT / "golden_candidates_review.md"
    lines = [
        "# 金标候选审核表",
        "",
        f"共 {len(rows)} 条：正样本 {len(rows) - len(negs)} 条，负样本 {len(negs)} 条。",
        "",
        "审核要点：",
        "1. 答案是否真的只靠该片段就能得出（看「片段摘录」列）；",
        "2. 问题措辞是否过于贴近原文（贴近的要改写，否则召回率虚高）；",
        "3. 负样本是否确实无答案。",
        "4. 审核通过后：去掉 `_` 开头的字段，**追加**到 `golden.jsonl`（不要覆盖已有条目），再跑 `python main.py eval`。",
        "",
        "| id | 问题 | 来源 | 章节 | 关键词 | 片段摘录 |",
        "|---|---|---|---|---|---|",
    ]
    for r in rows:
        kw = "、".join(r["expected_keywords"]) or "-"
        src = r["gold_sources"][0] if r["gold_sources"] else "-"
        lines.append(
            f"| {r['id']} | {r['question']} | {src} | {r['_title_path'] or '-'} | {kw} | {r['_excerpt'][:80]} |"
        )
    review.write_text("\n".join(lines), encoding="utf-8")

    print(f"\n候选写入 {out}")
    print(f"审核表写入 {review}")


if __name__ == "__main__":
    main()
