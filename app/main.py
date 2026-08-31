# -*- coding: utf-8 -*-
"""ChatBI FastAPI 入口"""
import base64
import logging
from pathlib import Path
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from app.agent.graph import run_agent
from app.rag.knowledge import _ensure_collection, _parse_metrics, reload as reload_kb
from app.config import config

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(title="零售 ChatBI 智能分析 Agent", version="0.1.0")

STATIC_DIR = Path(__file__).resolve().parent / "static"


# ---- HTTP Basic Auth 中间件 ----
def _check_basic_auth(auth_header: str) -> bool:
    """校验 Basic Auth 头，返回是否通过"""
    if not auth_header or not auth_header.startswith("Basic "):
        return False
    try:
        decoded = base64.b64decode(auth_header[6:]).decode("utf-8")
        username, password = decoded.split(":", 1)
        return username == config.AUTH_USER and password == config.AUTH_PASSWORD
    except Exception:
        return False


@app.middleware("http")
async def auth_middleware(request: Request, call_next):
    # 认证开关关闭时直接放行
    if not config.AUTH_ENABLED:
        return await call_next(request)
    # 健康检查接口放行（方便监控）
    if request.url.path == "/api/health":
        return await call_next(request)
    # 校验认证
    auth_header = request.headers.get("authorization", "")
    if not _check_basic_auth(auth_header):
        return JSONResponse(
            status_code=401,
            headers={"WWW-Authenticate": 'Basic realm="ChatBI"'},
            content={"detail": "需要认证"},
        )
    return await call_next(request)


class ChatRequest(BaseModel):
    question: str


class ChatResponse(BaseModel):
    status: str
    sql: str = ""
    columns: list = []
    rows: list = []
    row_count: int = 0
    report: str = ""
    answer: str = ""
    flow: list = []
    error: str = ""


@app.get("/")
def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "chatbi"}


@app.post("/api/chat")
def chat(req: ChatRequest):
    question = (req.question or "").strip()
    if not question:
        raise HTTPException(status_code=400, detail="问题不能为空")

    try:
        result = run_agent(question)
    except Exception as e:
        logger.exception("Agent 运行异常")
        raise HTTPException(status_code=500, detail=f"服务异常: {e}")

    return ChatResponse(
        status=result.get("status", "unknown"),
        sql=result.get("sql", ""),
        columns=(result.get("sql_result") or {}).get("columns", []),
        rows=(result.get("sql_result") or {}).get("rows", []),
        row_count=(result.get("sql_result") or {}).get("row_count", 0),
        report=result.get("report", ""),
        answer=result.get("answer", ""),
        flow=result.get("flow", []),
        error=result.get("error", ""),
    )


@app.get("/api/metrics")
def list_metrics():
    """返回 RAG 知识库中支持的指标口径列表"""
    try:
        _ensure_collection()
        import os
        if not os.path.exists(config.METRICS_DOC):
            return {"metrics": [], "count": 0}
        with open(config.METRICS_DOC, "r", encoding="utf-8") as f:
            blocks = _parse_metrics(f.read())
        return {"metrics": [b["meta"]["name"] for b in blocks], "count": len(blocks)}
    except Exception as e:
        logger.warning(f"获取指标列表失败: {e}")
        return {"metrics": [], "count": 0}


@app.post("/api/reload_kb")
def api_reload_kb():
    """重新加载指标知识库"""
    try:
        reload_kb()
        return {"status": "ok", "message": "知识库已重新加载"}
    except Exception as e:
        return JSONResponse(status_code=500, content={"status": "error", "message": str(e)})


# 静态资源
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
