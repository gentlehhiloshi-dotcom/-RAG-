# Enterprise RAG — Monorepo

企业级 RAG 知识库全栈项目：**FastAPI 后端 + Next.js 前端 + Chroma Server + Celery + MySQL**。

```
enterprise-rag/
├── backend/          # FastAPI、Celery、向量检索（详见 backend/README.md）
├── frontend/         # Next.js 对话界面
├── README.md         # 本文件
└── .gitignore
```

---

## 环境要求

| 组件 | 说明 |
|------|------|
| Python | 3.10+ |
| Node.js | 18+ |
| MySQL | 库名默认 `rag_chat` |
| Redis | 6379（`backend/docker compose up -d`） |
| Chroma CLI | 随 `pip install chromadb` 安装 |

---

## 快速启动（5 个终端）

### 1. 后端依赖

```bash
cd backend
copy .env.example .env
# 编辑 .env：DEEPSEEK_API_KEY、MySQL 等
pip install -r requirements.txt
docker compose up -d
```

### 2. Chroma Server

```bash
cd backend
scripts\run_chroma_server.bat
```

### 3. FastAPI

```bash
cd backend
python main.py
```

### 4. Celery（Windows 加 `-P solo`）

```bash
cd backend
celery -A tasks.celery_app worker -Q ingest -l info -P solo
```

### 5. 前端

```bash
cd frontend
npm install
npm run dev
```

| 入口 | 地址 |
|------|------|
| 前端 | http://localhost:3000 |
| API 文档 | http://127.0.0.1:8000/docs |
| Chroma | http://127.0.0.1:8001 |

---

## 推送到 GitHub

```bash
cd enterprise-rag
git init
git add .
git status   # 确认无 .env、uploads/、data/、说明.txt
git commit -m "Initial commit: enterprise RAG monorepo"
git remote add origin https://github.com/<你>/<仓库>.git
git push -u origin main
```

**切勿提交：** `.env`、`.env.local`、`backend/uploads/`、`backend/data/`、`说明.txt`。

---

## 文档

- 后端 API、OCR、配置项：[backend/README.md](backend/README.md)
- 前端环境变量示例：`frontend/.env.example`（如有）
