import os
from pathlib import Path
from urllib.parse import quote_plus

from dotenv import load_dotenv

load_dotenv()

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


def _resolve_data_path(env_value: str | None, default: str) -> str:
    raw = (env_value or default).strip()
    path = Path(raw)
    if not path.is_absolute():
        path = _PROJECT_ROOT / path
    return str(path.resolve())

# ---------- 第一阶段：文档上传与解析 ----------

UPLOAD_DIR = _resolve_data_path(os.getenv("UPLOAD_DIR"), "./uploads")

# 单文件最大体积（MB 转字节）
MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE_MB", 20)) * 1024 * 1024

# 批量上传单次最多文件数
MAX_BATCH_FILES = int(os.getenv("MAX_BATCH_FILES", 20))

# 允许上传的文件格式
ALLOWED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".pptx",
    ".txt",
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".bmp",
}

# 允许的 MIME 类型（浏览器上传时携带）
ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "text/plain",
    "image/png",
    "image/jpeg",
    "image/webp",
    "image/bmp",
}

# ---------- 第二阶段：文档切分与 Embedding ----------

# 单块最大字符数
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", 500))

# 相邻块重叠字符数
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", 50))

# 向量化提供商：local（本地模型）或 openai
EMBEDDING_PROVIDER = os.getenv("EMBEDDING_PROVIDER", "local").lower()

# OpenAI 配置（EMBEDDING_PROVIDER=openai 时必填）
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_EMBEDDING_MODEL = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")

# 本地 Sentence-Transformers 模型
LOCAL_EMBEDDING_MODEL = os.getenv(
    "LOCAL_EMBEDDING_MODEL",
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
)

# 批量向量化大小
EMBEDDING_BATCH_SIZE = int(os.getenv("EMBEDDING_BATCH_SIZE", 32))

# Chroma：客户端走 HttpClient，数据由独立 Chroma Server 写入 CHROMA_PERSIST_DIR
CHROMA_HOST = os.getenv("CHROMA_HOST", "127.0.0.1")
CHROMA_PORT = int(os.getenv("CHROMA_PORT", "8001"))
CHROMA_SSL = os.getenv("CHROMA_SSL", "false").lower() in ("1", "true", "yes")
CHROMA_PERSIST_DIR = _resolve_data_path(os.getenv("CHROMA_PERSIST_DIR"), "./data/chroma")
CHROMA_COLLECTION_NAME = os.getenv("CHROMA_COLLECTION_NAME", "rag_documents")
_scheme = "https" if CHROMA_SSL else "http"
CHROMA_SERVER_URL = f"{_scheme}://{CHROMA_HOST}:{CHROMA_PORT}"

# ---------- 第三阶段：RAG 检索与 AI 问答 ----------

RAG_TOP_K = int(os.getenv("RAG_TOP_K", 6))
RAG_FETCH_K = int(os.getenv("RAG_FETCH_K", 30))
RAG_FULL_SCAN_MAX = int(os.getenv("RAG_FULL_SCAN_MAX", 500))
RAG_KEYWORD_BOOST_FILENAME = float(os.getenv("RAG_KEYWORD_BOOST_FILENAME", "0.35"))
RAG_KEYWORD_BOOST_BODY = float(os.getenv("RAG_KEYWORD_BOOST_BODY", "0.12"))
RAG_FILENAME_RESERVE_SLOTS = int(os.getenv("RAG_FILENAME_RESERVE_SLOTS", "2"))

# LLM 提供商：openai 或 deepseek
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "deepseek").lower()

# 对话模型名称（OpenAI: gpt-4o-mini；DeepSeek: deepseek-chat）
LLM_MODEL = os.getenv("LLM_MODEL", "deepseek-chat")

# DeepSeek 配置（LLM_PROVIDER=deepseek 时必填）
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")

# LLM 生成参数
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.3"))
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "2048"))

# ---------- 第四阶段：多轮对话与 MySQL ----------

MYSQL_HOST = os.getenv("MYSQL_HOST", "127.0.0.1")
MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "rag_chat")

# SQLAlchemy 连接 URL（密码含 @、# 等特殊字符时需 URL 编码）
def _build_database_url() -> str:
    user = quote_plus(MYSQL_USER)
    password = quote_plus(MYSQL_PASSWORD)
    return (
        f"mysql+pymysql://{user}:{password}@{MYSQL_HOST}:{MYSQL_PORT}"
        f"/{MYSQL_DATABASE}?charset=utf8mb4"
    )


DATABASE_URL = os.getenv("DATABASE_URL") or _build_database_url()

# 是否打印 SQL（调试用）
DB_ECHO = os.getenv("DB_ECHO", "false").lower() in ("1", "true", "yes")

# 多轮记忆：保留最近 N 轮对话（1 轮 = 用户 + 助手各 1 条）
CHAT_MEMORY_ROUNDS = int(os.getenv("CHAT_MEMORY_ROUNDS", "5"))

# ---------- 文档图片 OCR（扫描件 / PPT / 截图） ----------

# 是否启用 OCR（需本机安装 Tesseract）
OCR_ENABLED = os.getenv("OCR_ENABLED", "true").lower() in ("1", "true", "yes")

# Tesseract 语言包，中文文档建议 chi_sim+eng
OCR_LANG = os.getenv("OCR_LANG", "chi_sim+eng")

# Windows 可指定 tesseract.exe 路径
TESSERACT_CMD = os.getenv("TESSERACT_CMD", "")

# PDF 某页文字少于此数时，对该页整页做 OCR
PDF_OCR_MIN_CHARS = int(os.getenv("PDF_OCR_MIN_CHARS", "30"))

# PDF 整页渲染 OCR 的分辨率
PDF_OCR_DPI = int(os.getenv("PDF_OCR_DPI", "150"))

# ---------- 第五阶段：Redis + Celery 异步任务 ----------

REDIS_URL = os.getenv("REDIS_URL", "redis://127.0.0.1:6379/0")
CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL", REDIS_URL)
CELERY_RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND", "redis://127.0.0.1:6379/1")
