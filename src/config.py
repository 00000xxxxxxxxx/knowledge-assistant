"""配置加载：YAML 提供默认值，环境变量负责密钥与地址覆盖。"""
from __future__ import annotations

import os
from pathlib import Path

import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent

load_dotenv(ROOT / ".env")


def load_config(path: str | None = None) -> dict:
    cfg_path = Path(path) if path else ROOT / "config.yaml"
    with open(cfg_path, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    cfg["embedding"]["api_key"] = os.getenv("EMBEDDING_API_KEY", "")
    cfg["embedding"]["base_url"] = os.getenv(
        "EMBEDDING_BASE_URL", "https://api.siliconflow.cn/v1"
    )
    # 模型名也允许用环境变量覆盖，换服务商时只改 .env，不动代码与 yaml
    cfg["embedding"]["model"] = os.getenv("EMBEDDING_MODEL") or cfg["embedding"]["model"]
    cfg["llm"]["api_key"] = os.getenv("LLM_API_KEY", "")
    cfg["llm"]["base_url"] = os.getenv("LLM_BASE_URL", "https://api.siliconflow.cn/v1")
    cfg["llm"]["model"] = os.getenv("LLM_MODEL") or cfg["llm"]["model"]
    return cfg


def resolve(p: str | Path) -> Path:
    """把配置里的相对路径解析为相对项目根目录的绝对路径。"""
    path = Path(p)
    return path if path.is_absolute() else ROOT / path
