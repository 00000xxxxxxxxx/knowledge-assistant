"""HTTP 服务：一个 /ask 接口，便于演示和后续接前端。"""
from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from .config import load_config
from .generate import LLMClient, answer
from .retrieve import Retriever

_state: dict = {}
WEB_INDEX = Path(__file__).resolve().parent.parent / "web" / "index.html"


@asynccontextmanager
async def lifespan(app: FastAPI):
    cfg = load_config()
    _state["cfg"] = cfg
    _state["retriever"] = Retriever(cfg)
    _state["llm"] = LLMClient(cfg)
    yield
    _state.clear()


app = FastAPI(title="Knowledge Assistant", lifespan=lifespan)


class HistoryItem(BaseModel):
    question: str
    answer: str = ""


class AskRequest(BaseModel):
    question: str
    # P4 多轮：前端可传最近几轮，改写检索 query 用；不传就是单轮
    history: list[HistoryItem] = []


@app.get("/health")
def health() -> dict:
    return {"ok": True, "chunks": len(_state.get("retriever").vec.chunks) if _state else 0}


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(WEB_INDEX)


@app.post("/ask")
def ask(req: AskRequest) -> dict:
    question = req.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="问题不能为空")
    if not _state:
        raise HTTPException(status_code=503, detail="服务尚未就绪")
    # 把上游额度/超时等异常映射成 502，前端能拿到可读原因，而不是裸 500
    try:
        return answer(
            question,
            _state["retriever"],
            _state["llm"],
            _state["cfg"],
            history=[h.model_dump() for h in req.history],
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"问答链路调用失败：{exc}") from exc
