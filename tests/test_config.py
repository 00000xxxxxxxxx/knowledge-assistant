"""配置加载单测：环境变量覆盖服务商与模型名。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.config import load_config, resolve  # noqa: E402


def test_env_overrides_provider_and_models(monkeypatch):
    monkeypatch.setenv("EMBEDDING_BASE_URL", "https://open.bigmodel.cn/api/paas/v4")
    monkeypatch.setenv("EMBEDDING_MODEL", "embedding-3")
    monkeypatch.setenv("LLM_BASE_URL", "https://open.bigmodel.cn/api/paas/v4")
    monkeypatch.setenv("LLM_MODEL", "glm-4-flash")
    cfg = load_config()
    assert cfg["embedding"]["base_url"] == "https://open.bigmodel.cn/api/paas/v4"
    assert cfg["embedding"]["model"] == "embedding-3"
    assert cfg["llm"]["model"] == "glm-4-flash"


def test_defaults_when_env_missing(monkeypatch):
    """无环境变量时，模型名回落到 config.yaml，地址回落到代码默认（硅基流动）。

    不写死具体模型名：仓库默认值与本地 .env 可以不同，这里只验证「回落链路」。
    """
    import yaml

    for key in ("EMBEDDING_BASE_URL", "EMBEDDING_MODEL", "LLM_BASE_URL", "LLM_MODEL"):
        monkeypatch.delenv(key, raising=False)
    cfg = load_config()
    raw = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    assert cfg["embedding"]["model"] == raw["embedding"]["model"]
    assert cfg["llm"]["model"] == raw["llm"]["model"]
    assert cfg["embedding"]["base_url"] == "https://api.siliconflow.cn/v1"
    assert cfg["llm"]["base_url"] == "https://api.siliconflow.cn/v1"


def test_resolve_keeps_absolute_path(tmp_path):
    assert resolve(tmp_path) == tmp_path
