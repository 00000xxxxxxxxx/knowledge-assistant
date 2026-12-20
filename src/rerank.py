"""重排（P2）：对融合后的候选再打一次相关性分，纠正"召回对但排得低"。

为什么放在 RRF 之后、每文档配额之前（面试可讲）：
- 放在融合前：单路召回各排各的，跨路可比性问题没解决；
- 放在配额后：候选已经被砍到 5 条，重排能动的空间太小；
- 放在中间：先拿融合的 20 条做精排，再按配额保证来源多样性，最后取 top-k。

接口用服务商的 /rerank（硅基流动、Jina 等同一形状），失败直接抛错，
由上层统一映射成 502，不做静默降级——否则指标会悄悄变成"没开重排"。
"""
from __future__ import annotations

import os

try:
    import httpx
except ImportError:  # 本机只装了接口兼容的 httpx2
    import httpx2 as httpx


class RerankClient:
    def __init__(self, cfg: dict):
        r = cfg.get("retrieval", {})
        self.model = os.getenv("RERANK_MODEL") or r.get("rerank_model", "")
        self.base_url = (
            os.getenv("RERANK_BASE_URL") or cfg["embedding"]["base_url"]
        ).rstrip("/")
        # 多数服务商的重排与 embedding 共用 key，允许 RERANK_API_KEY 单独覆盖
        self.api_key = os.getenv("RERANK_API_KEY") or cfg["embedding"].get("api_key", "")
        if not self.model:
            raise SystemExit("enable_rerank 为 true，但未配置 retrieval.rerank_model")
        if not self.api_key:
            raise SystemExit("缺少 RERANK_API_KEY（或 EMBEDDING_API_KEY）")

    def rerank(
        self, query: str, documents: list[str], top_n: int | None = None
    ) -> list[tuple[int, float]]:
        """返回 [(候选下标, 相关性分数)]，按分数从高到低。"""
        if not documents:
            return []
        payload: dict = {"model": self.model, "query": query, "documents": documents}
        if top_n:
            payload["top_n"] = top_n
        with httpx.Client(timeout=30) as client:
            resp = client.post(
                f"{self.base_url}/rerank",
                json=payload,
                headers={"Authorization": f"Bearer {self.api_key}"},
            )
            resp.raise_for_status()
            data = resp.json()
        pairs = [(int(x["index"]), float(x["relevance_score"])) for x in data.get("results", [])]
        return sorted(pairs, key=lambda p: -p[1])
