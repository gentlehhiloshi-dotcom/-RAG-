import logging
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import router
from app.database.connection import init_db
from app.config.settings import (
    UPLOAD_DIR,
    CHROMA_SERVER_URL,
    CHUNK_SIZE,
    CHUNK_OVERLAP,
    EMBEDDING_PROVIDER,
    RAG_TOP_K,
    LLM_PROVIDER,
    LLM_MODEL,
    CHAT_MEMORY_ROUNDS,
    MYSQL_DATABASE,
)
from app.utils.file_utils import ensure_dir

# 配置全局日志格式
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

ensure_dir(UPLOAD_DIR)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用启动时初始化 MySQL 表结构。"""
    try:
        init_db()
        logger.info("MySQL 已连接，数据库：%s", MYSQL_DATABASE)
    except Exception as e:
        logger.error("MySQL 初始化失败，请检查 .env 数据库配置：%s", e)
        raise
    yield


app = FastAPI(
    title="企业级 RAG 知识库系统",
    description="阶段一至五：RAG、多轮对话、MySQL、Redis 异步入库",
    version="0.5.0",
    lifespan=lifespan,
)

# 允许跨域（开发阶段放开所有来源）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由，所有接口带 /api 前缀
app.include_router(router)

# 前端静态页面（知识库上传 + 对话）
STATIC_DIR = Path(__file__).resolve().parent / "static"
if STATIC_DIR.is_dir():
    app.mount("/ui", StaticFiles(directory=STATIC_DIR, html=True), name="ui")


@app.get("/", include_in_schema=False)
async def root():
    """根路径跳转到前端。"""
    return RedirectResponse(url="/ui/")


if __name__ == "__main__":
    logger.info("=" * 50)
    logger.info("RAG 知识库系统启动")
    logger.info(
        "chunk_size=%s, overlap=%s, embedding=%s, top_k=%s, llm=%s/%s, memory_rounds=%s",
        CHUNK_SIZE,
        CHUNK_OVERLAP,
        EMBEDDING_PROVIDER,
        RAG_TOP_K,
        LLM_PROVIDER,
        LLM_MODEL,
        CHAT_MEMORY_ROUNDS,
    )
    logger.info("前端页面：http://127.0.0.1:8000/ui/")
    logger.info("Chroma Server：%s（需先启动 scripts/run_chroma_server.bat）", CHROMA_SERVER_URL)
    logger.info("接口文档：http://127.0.0.1:8000/docs")
    logger.info("=" * 50)
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
