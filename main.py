"""命令行入口：ingest / index / ask / eval / serve。"""
from __future__ import annotations

import argparse
from collections import Counter

from src.config import load_config


def main() -> None:
    parser = argparse.ArgumentParser(description="企业知识助手")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("ingest", help="解析语料并切分为 chunk")
    sub.add_parser("index", help="生成 embedding 并构建索引")
    p_eval = sub.add_parser("eval", help="跑金标集并输出报告")
    p_eval.add_argument("--golden", default="golden.jsonl", help="金标文件，可用 golden_multi.jsonl 跑多轮")

    p_ask = sub.add_parser("ask", help="单次问答")
    p_ask.add_argument("question")

    p_serve = sub.add_parser("serve", help="启动 HTTP 服务")
    p_serve.add_argument("--host", default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=8000)

    args = parser.parse_args()
    cfg = load_config()

    if args.cmd == "ingest":
        from src.ingest import run_ingest

        chunks = run_ingest(cfg)
        dist = Counter(c.kind for c in chunks)
        print(f"解析完成：{len(chunks)} 个 chunk")
        print(f"类型分布：{dict(dist)}")

    elif args.cmd == "index":
        from src.index import build_index

        idx = build_index(cfg)
        print(f"索引完成：{idx.vectors.shape[0]} 个向量，维度 {idx.vectors.shape[1]}")

    elif args.cmd == "ask":
        from src.generate import LLMClient, answer
        from src.retrieve import Retriever

        res = answer(args.question, Retriever(cfg), LLMClient(cfg), cfg)
        print("\n回答：\n" + res["answer"])
        if res["sources"]:
            print("\n来源：")
            for s in res["sources"]:
                print(f"  [{s['idx']}] {s['source']} · {s['title_path']} (cos={s['vector_score']})")
        print(f"\n耗时 {res['total_latency_ms']}ms")

    elif args.cmd == "eval":
        from pathlib import Path

        from src.evaluate import run_eval
        from src.generate import LLMClient
        from src.retrieve import Retriever

        # 不同金标文件写不同报告，避免多轮评测覆盖主评测证据
        stem = Path(args.golden).stem
        if stem == "golden":
            report_path, details_path = "eval_report.md", "eval_details.json"
        else:
            report_path, details_path = f"eval_report_{stem}.md", f"eval_details_{stem}.json"
        run_eval(
            cfg,
            Retriever(cfg),
            LLMClient(cfg),
            golden=args.golden,
            report_path=report_path,
            details_path=details_path,
        )

    elif args.cmd == "serve":
        import uvicorn

        uvicorn.run("src.api:app", host=args.host, port=args.port)


if __name__ == "__main__":
    main()
