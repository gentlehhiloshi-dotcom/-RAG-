# 企业级 RAG 知识库系统

基于 **FastAPI + Chroma（HttpClient）+ Celery + MySQL + DeepSeek** 的企业级检索增强生成（RAG）知识库。  
配套 **Next.js** 前端（`ragfront` 目录），支持上传、多轮对话、向量库管理与引用原文查看。

| 阶段 | 功能 |
|------|------|
| 阶段一 | 文档上传与解析（PDF / DOCX / PPTX / 图片 / TXT + OCR） |
| 阶段二 | 文档切分、Embedding、Chroma 向量入库 |
| 阶段三 | 混合检索（向量 + 文件名 + 关键词）与 AI 问答 |
| 阶段四 | 多轮对话 + MySQL 聊天记录持久化 |
| 阶段五 | Redis + Celery 异步入库 + 任务状态轮询 |

---

## 架构概览

```
┌─────────────┐     HTTP      ┌──────────────────┐
│  Next.js    │ ────────────► │  FastAPI :8000   │
│  ragfront   │               │  Celery Worker   │
└─────────────┘               └────────┬─────────┘
                                       │ HttpClient
                                       ▼
                              ┌──────────────────┐
                              │ Chroma Server    │
                              │ :8001            │
                              └────────┬─────────┘
                                       │
                    ┌──────────────────┼──────────────────┐
                    ▼                  ▼                  ▼
               MySQL            Redis              data/chroma
            (聊天记录)        (任务队列)           (向量持久化)
```

**说明：** 向量库通过 **Chroma Server** 单进程持有索引，FastAPI 与 Celery 均通过 `HttpClient` 访问，避免 Windows 下双进程 `PersistentClient` 导致的 HNSW 不同步问题。

---

## 项目结构（monorepo 中的 backend）

```
enterprise-rag/
├── backend/                  # 本目录
│   ├── app/
│   ├── tasks/
│   ├── scripts/
│   ├── main.py
│   └── requirements.txt
└── frontend/                 # Next.js 界面
```

---

## 环境要求

| 组件 | 版本 / 说明 |
|------|-------------|
| Python | 3.10+ |
| Node.js | 18+（前端） |
| MySQL | 8.x，库名默认 `rag_chat` |
| Redis | 6379（`docker compose up -d` 或本机） |
| Tesseract | 可选，OCR 中文需 `chi_sim` 语言包 |
| DeepSeek API Key | 或 OpenAI Key（见 `.env`） |

---

## 快速启动

### 1. 准备 MySQL

```sql
CREATE DATABASE rag_chat CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 2. 配置环境变量

```bash
copy .env.example .env
```

至少填写：

- `DEEPSEEK_API_KEY`（或 OpenAI 相关配置）
- `MYSQL_USER` / `MYSQL_PASSWORD` / `MYSQL_DATABASE`
- `CHROMA_HOST=127.0.0.1`、`CHROMA_PORT=8001`（与 Chroma Server 一致）

### 3. 安装 Python 依赖

```bash
pip install -r requirements.txt
```

### 4. 启动 Redis

```bash
docker compose up -d
```

### 5. 启动服务（按顺序，各开一个终端）

**终端 1 — Chroma Server（必须先启动）**

```bash
scripts\run_chroma_server.bat
# 或：chroma run --path data/chroma --host 127.0.0.1 --port 8001
```

**终端 2 — FastAPI**

```bash
python main.py
```

**终端 3 — Celery Worker（Windows 必须加 -P solo）**

```bash
celery -A tasks.celery_app worker -Q ingest -l info -P solo
```

**终端 4 — Next.js 前端（可选，推荐）**

```bash
cd ../frontend
npm install
npm run dev
```

| 入口 | 地址 |
|------|------|
| Next.js 前端 | http://localhost:3000 |
| 内置静态页 | http://127.0.0.1:8000/ui/ |
| Swagger 文档 | http://127.0.0.1:8000/docs |
| Chroma Server | http://127.0.0.1:8001 |

前端默认通过 Next.js 代理访问 `http://127.0.0.1:8000/api`。

---

## 前端功能（frontend）

- 多轮对话、会话列表（重命名 / 删除）
- 文档批量上传与入库进度
- **向量库总览**：查看各文档 chunk 数，管理员/编辑者可选择性删除向量
- **文档引用**：查看原文、查看全部引用片段
- 主题 / 头像等个性化设置

登录角色说明（前端本地模拟）：

- **管理员 / 编辑者**：可上传文档、删除向量库中的文档
- **访客**：仅对话与查看

---

## 主要 API

### 上传与索引

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/upload` | 单文件上传，返回 `task_id` |
| POST | `/api/upload/batch` | 批量上传 |
| GET | `/api/task/{task_id}` | 入库任务状态 |
| GET | `/api/index/status` | 索引是否就绪 |

### 问答

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/chat` | RAG 多轮问答，返回 `answer`、`history`、`sources` |
| DELETE | `/api/sessions/{session_id}` | 删除 MySQL 中该会话的全部消息 |

### 向量库管理

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/knowledge/stats` | 向量总数、各文件 chunk 数、HNSW 健康状态 |
| DELETE | `/api/knowledge/documents/{filename}` | 按文件名删除向量（不删 uploads 原文件） |
| POST | `/api/admin/repair-chroma` | 重建 HNSW 索引 |
| POST | `/api/admin/reset-chroma` | 清空向量库 |

### 健康检查

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/health` | API 与 Chroma Server 连通性 |

---

## 异步入库流程

```
上传 → 保存 uploads/ → file_tasks(pending) → Redis 队列
     → Celery: 解析/OCR → 切分 → Embedding → Chroma Server
     → HNSW 验收通过 → success
```

入库完成前调用 `/api/chat` 会返回 503，请等待 `GET /api/index/status` 中 `ready: true`。

---

## OCR 说明

| 场景 | 处理方式 |
|------|----------|
| 扫描版 PDF | 整页渲染 OCR |
| Word / PPT 内嵌图片 | 抽图 OCR 拼入正文 |
| 直接上传 PNG/JPG | 整图 OCR |

Windows 需安装 [Tesseract](https://github.com/UB-Mannheim/tesseract/wiki) 并勾选 **chi_sim**。  
非默认安装路径时在 `.env` 设置 `TESSERACT_CMD`。  
`OCR_ENABLED=false` 可关闭 OCR。

---

## 配置参考

完整变量见 `.env.example`。常用项：

| 变量 | 默认 | 说明 |
|------|------|------|
| `CHROMA_HOST` / `CHROMA_PORT` | 127.0.0.1 / 8001 | Chroma Server 地址 |
| `CHROMA_PERSIST_DIR` | ./data/chroma | Server 持久化目录 |
| `EMBEDDING_PROVIDER` | local | `local` 或 `openai` |
| `LLM_PROVIDER` | deepseek | `deepseek` 或 `openai` |
| `RAG_TOP_K` | 6 | 检索返回条数 |
| `CHAT_MEMORY_ROUNDS` | 5 | 多轮记忆轮数 |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` | 500 / 50 | 切分参数 |

---

## 常见问题

**Q: `/api/health` 显示 `chroma_connected: false`**  
A: 先运行 `scripts\run_chroma_server.bat`，确认 8001 端口未被占用。

**Q: 上传后一直 indexing**  
A: 确认 Celery Worker 与 Redis 已启动；查看 Worker 终端日志。

**Q: 删除向量库中的文档后还能检索到？**  
A: `DELETE /api/knowledge/documents/{filename}` 只删 Chroma 向量，磁盘 `uploads/` 仍在；需重新上传才会再次入库。

**Q: Windows 上 Celery 报错**  
A: Worker 必须加 `-P solo`。

---

## 技术栈

- **后端：** FastAPI、SQLAlchemy、Celery、Redis、ChromaDB（HttpClient）、Sentence-Transformers
- **LLM：** DeepSeek / OpenAI
- **前端：** Next.js 16、React 19、Tailwind CSS、Radix UI

---

## License

学习 / 个人项目使用。部署生产环境前请自行评估安全与密钥管理。
