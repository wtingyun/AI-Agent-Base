# ai-agent-base

> 企业知识库问答 + Agent 过程观测的全栈底座：FastAPI + LangGraph + PostgreSQL(pgvector) + Vue 3。
> 单仓库（monorepo），后端在 `backend/`，前端在 `web/`。

![Python 3.13](https://img.shields.io/badge/python-3.13-blue)
![Vue 3](https://img.shields.io/badge/vue-3.x-brightgreen)
![License MIT](https://img.shields.io/badge/license-MIT-yellow)

---

## 1. 这个项目是什么

我正在做的两个应用共用这一套底座：

1. **企业知识库问答 + 审批工作流**——把散落的制度文档变成可追问、可溯源、能拒答的问答系统，并用 LangGraph 串起「检索 → 生成 → 自检 → 人工确认」的业务闭环。
2. **Agent 运行观测与评测面板**——把 Agent 的每次执行变成可视、可对比、可回归的数据：节点耗时、工具调用轨迹、token 成本、两个版本之间的指标差异。

本仓库负责**底座部分**：统一技术栈、数据层、配置边界、CI、一键部署。业务模块在上面叠加，不再重复搭环境。

**它不是什么**：不是一个能跑的 demo，也不是 LangChain 教程的复刻。它刻意保留了评测集、成本埋点、状态机、版本可回溯这些「教程项目里没有、但真实系统必须有」的东西。

### 架构

```mermaid
flowchart LR
  U[浏览器 / Vue 3 SPA] -->|/api 反向代理| N[Nginx]
  N --> F[FastAPI]
  F --> G[LangGraph 工作流]
  F --> R[(PostgreSQL + pgvector)]
  G --> LLM[LLM / Embedding API]
  G -->|astream_events| F
  F -->|SSE 流式| U
```

**非目标**（明确不做，避免范围失控）：多模态输入、语音、模型微调、分布式部署、多租户权限体系。

---

## 2. 当前进度

| 模块 | 状态 | 说明 |
|---|---|---|
| FastAPI 服务 + 健康检查 | 已完成 | `/health` 同时探活数据库 |
| 配置管理（pydantic-settings） | 已完成 | `.env` 类型安全，关键项缺失即启动失败 |
| SQLModel 数据层 | 已完成 | PostgreSQL 为默认，SQLite 仅早期原型 |
| LangGraph 最小图 + 单测 | 已完成 | 编译、调用、断言全链路打通 |
| Vue 3 + Vite + TS + Tailwind | 已完成 | 开发代理 + 生产 Nginx 反代双通路 |
| Docker Compose 一键起 | 已完成 | `db` 健康检查通过后才拉起 backend |
| Ruff + pytest + GitHub Actions | 已完成 | 后端 lint/test、前端 build 双 job |
| 公网部署 | 已完成 | 前端 Vercel，后端轻量云服务器 + HTTPS |
| 文档摄取管道（解析/切块/向量化） | 进行中 | W2 |
| 混合检索 + rerank + SSE 流式问答 | 待开始 | W3 |
| 审批工作流（`interrupt` 人工确认） | 待开始 | W4 |
| 评测集与切块策略对比报告 | 待开始 | W5 |

---

## 3. 快速开始

### 前置依赖

```bash
git --version
uv --version          # 缺失则：curl -LsSf https://astral.sh/uv/install.sh | sh
node --version        # >= 20
docker --version      # Docker Desktop 或 CLI 均可
```

### 方式 A：一条命令起全套（先跑这个验收环境）

```bash
cp backend/.env.example backend/.env      # 填入 OPENAI_API_KEY
docker compose up -d --build

curl http://localhost:8000/health         # {"status":"ok","db":"ok","env":"dev"}
open http://localhost:5173                # 首页显示「后端正常」即联调通过
```

### 方式 B：开发模式（热重载，日常写代码用这个）

```bash
# 终端 1：只起数据库
cd backend && docker compose -f docker-compose.dev.yml up -d db
docker compose -f docker-compose.dev.yml exec db psql -U postgres -d agentdb \
  -c "CREATE EXTENSION IF NOT EXISTS vector;"

# 终端 2：后端（--reload 热重载）
cd backend
uv sync
uv run uvicorn app.main:app --reload --port 8000

# 终端 3：前端（Vite 把 /api 代理到 127.0.0.1:8000）
cd web
npm install
npm run dev
```

浏览器打开 `http://localhost:5173`，看到绿色「后端正常」即完成 W1 验收。

### 跑测试与检查

```bash
cd backend
uv run pytest -q              # 单元 + 端到端（e2e 需要 Postgres 在跑）
uv run ruff check .           # 静态检查
uv run ruff format .          # 格式化

cd ../web
npm run build                 # 类型检查随构建一起跑
```

---

## 4. 环境变量

后端读取 `backend/.env`（**已 gitignore，不提交**）；`backend/.env.example` 只写键名，随仓库提交。

| 变量 | 必填 | 默认值 | 说明 |
|---|---|---|---|
| `APP_ENV` | 否 | `dev` | `dev` / `staging` / `prod`，控制日志与调试端点 |
| `DATABASE_URL` | 是 | `postgresql+psycopg://postgres:postgres@localhost:5432/agentdb` | 容器内把 `localhost` 换成服务名 `db` |
| `OPENAI_API_KEY` | 是 | 空 | LLM 与 Embedding 调用；缺失时摄取与问答接口返回 503 |
| `EMBEDDING_MODEL` | 否 | `text-embedding-3-small` | 换模型必须同步改向量列维度，见第 10 节 |
| `LLM_MODEL` | 否 | `gpt-4o-mini` | 生成侧模型 |
| `UPLOAD_DIR` | 否 | `./data/uploads` | 原始文件落盘目录 |
| `LOG_LEVEL` | 否 | `INFO` | `DEBUG` 时打印 SQL |
| `CORS_ORIGINS` | 否 | `http://localhost:5173` | 逗号分隔；生产换成实际域名 |
| `LANGSMITH_API_KEY` | 否 | 空 | 可选，接入 LangSmith 可观测 |
| `TEST_DATABASE_URL` | 否 | 空 | CI 中让 e2e 测试连 service container，而不读 `.env` |

前端只用到一个变量：

| 变量 | 说明 |
|---|---|
| `VITE_API_BASE` | 留空走同源 `/api` 代理（开发 + Nginx 部署两种场景都适用）；跨域直连后端时填完整域名 |

---

## 5. 目录结构

```text
ai-agent-base/
├── docker-compose.yml          # 生产/演示编排：db + backend + web
├── docker-compose.dev.yml      # 仅数据库，供本地热重载开发
├── .github/workflows/ci.yml    # 后端 lint+test、前端 build
├── docs/
│   ├── log.md                  # 每日进度日志
│   └── decisions.md            # 设计取舍记录（ADR 风格）
├── backend/
│   ├── pyproject.toml          # uv 依赖 + ruff/pytest 配置
│   ├── uv.lock                 # 必须提交：锁定版本，保证 CI 与本地一致
│   ├── Dockerfile
│   ├── .env.example
│   ├── app/
│   │   ├── main.py             # 入口：CORS、路由注册、init_db / init_indexes
│   │   ├── api/                # 路由层——只做参数校验与调用，不写业务
│   │   │   ├── health.py
│   │   │   └── documents.py    # 上传 / 状态查询 / 重跑
│   │   ├── core/               # config.py / db.py / logging.py
│   │   ├── models/             # SQLModel 表：Document / Chunk / RunRecord
│   │   ├── services/           # 业务逻辑
│   │   │   └── ingest/         # parsers / clean / splitters / embedder / pipeline / repository
│   │   └── graphs/             # LangGraph 定义（与 services 分开，便于版本化）
│   └── tests/
│       ├── fixtures/           # 由代码生成，不往仓库塞二进制
│       ├── test_health.py
│       ├── test_graph.py
│       └── test_pipeline_e2e.py
└── web/
    ├── vite.config.ts          # Tailwind v4 插件 + /api 开发代理
    ├── Dockerfile              # 多阶段：node 构建 → nginx 托管
    ├── nginx.conf              # 含 proxy_buffering off（SSE 必需）
    └── src/
        ├── api/client.ts       # fetch 统一出口
        ├── composables/        # useHealth / 后续 useAgentStream
        ├── components/
        ├── views/Home.vue
        ├── stores/             # Pinia：只放全局会话与筛选状态
        └── router/index.ts
```

**分层的唯一目的**：加功能时只新增文件，不改动已有文件。项目二的「评测中心」应该是一个新 router + 新 service，而不是往 `documents.py` 里继续堆 if。

---

## 6. API 一览

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/health` | 服务与数据库探活 |
| `GET` | `/` | 返回服务名与环境 |
| `POST` | `/documents/upload?strategy=parent_child` | 批量上传，按内容哈希去重，后台异步处理 |
| `GET` | `/documents/{id}` | 状态机与处理日志（chunk 数 / token 数 / 各阶段耗时） |
| `POST` | `/documents/{id}/reprocess` | 换切块策略或解析修复后重跑 |
| `GET` | `/search?q=&k=5` | 向量相似度检索（W2 冒烟版，W3 升级为混合检索） |

交互式文档：`http://localhost:8000/docs`。

---

## 7. 质量与 CI

- **Ruff**：`select = ["E","F","I","UP","B","SIM"]`，`line-length = 100`，target `py313`。
- **pytest**：覆盖配置加载、健康检查、LangGraph 编译与调用、文档去重、解析器与切块器。
- **向量化在 CI 中打桩**（mock 成固定维度随机向量）——真实 API 调用只在本地跑一次，结果记进文档。这样 CI 不烧额度，也不会因网络抖动变红。
- **GitHub Actions**：两个 job（backend / frontend），push 到 `main` 与 PR 触发；backend job 带 pgvector service container。

```yaml
name: CI
on:
  push: { branches: [main] }
  pull_request: {}
jobs:
  backend:
    # setup-uv -> uv sync --frozen -> ruff check -> pytest（连 service container 的 pgvector）
  frontend:
    # setup-node(20) -> npm ci -> npm run build
```

---

## 8. 部署

```bash
# 服务器上
git clone https://github.com/wtingyun/AI-Agent-Base.git && cd ai-agent-base
cp backend/.env.example backend/.env && vim backend/.env
docker compose up -d --build
```

安全组放行 80/443，Nginx 反向代理 + Let's Encrypt 免费证书。前端也可以单独走 Vercel：Root Directory 选 `web`，Build Command `npm run build`，Output Directory `dist`。

**两个必踩坑，本仓库已提前处理：**

1. **SSE 被缓冲**：`nginx.conf` 的 `/api/` 段必须 `proxy_buffering off; proxy_cache off; proxy_read_timeout 3600s;`，否则流式问答看起来像一次性返回。
2. **容器内连接串**：backend 连数据库要用服务名 `db`，不是 `localhost`——`postgresql+psycopg://postgres:postgres@db:5432/agentdb`。

---

## 9. 设计取舍

| 决策 | 备选方案 | 为什么这么选 | 付出的代价 |
|---|---|---|---|
| uv 管理依赖 | poetry / pdm | 虚拟环境、依赖解析、锁文件、运行器合成一件事，速度快 | 新人需额外熟悉一层命令 |
| pgvector | Qdrant / Milvus | 与业务数据同库，事务一致、单容器运维、当前数据量够用 | 千万级向量后需重新评估；索引调优不如专用库 |
| SQLModel | 裸 SQLAlchemy / Django ORM | 表模型与 Pydantic 校验共用一套定义，与 FastAPI 零胶水集成 | HNSW 等 PG 特性表达别扭，改用原生 SQL 建索引 |
| 开发环境直接用 PostgreSQL | SQLite | 向量列 / HNSW / 全文索引都是 PG 特性，避免「写两套再迁一次」 | 本地必须起 Docker，冷启动慢几秒 |
| LangGraph | 裸 Chain / LlamaIndex workflow | 需要显式状态、条件路由与 `interrupt` 人工确认节点 | 状态字段拼错时报错晦涩，靠最小图先打通链路 |
| Vue 3 + TypeScript | React | 既有前端积累主要是 Vue 生态，复用而非重学 | 部分观测类库的示例只有 React 版，需自己翻译 |
| SSE 单向流 | WebSocket / gRPC stream | 流式输出是单向场景，HTTP 语义最简单，代理与部署链路成熟 | 未来做双向协同需另开通道 |
| 文档不物理删除，标记 `superseded` | 覆盖写 | 保留版本才能回答「上一版索引和这一版检索效果差在哪」 | 存储增长，需要按版本清理策略 |
| monorepo | 前后端分仓 | 只维护一个链接，CI 一次跑通全链路 | Actions 缓存需按子目录分别配置 |

---

## 10. 已知限制

1. **PDF 仅支持文本型**。扫描件与图片型 PDF 不会报错但提取结果为空；复杂多栏排版可能出现文字顺序错乱。后续可接 MinerU 或 unstructured。
2. **Embedding 模型与向量列维度绑定**。`Vector(1536)` 对应 `text-embedding-3-small`；换模型必须同步改列定义并重建索引，否则插入直接报类型错误。
3. **切块策略默认 `parent_child`**，`fixed` / `semantic` 已实现但参数尚未做网格搜索，效果对比在 W5 评测报告中给出。
4. **鉴权只有骨架**。当前没有用户体系，`/documents` 与 `/search` 均为公开接口，演示环境不要放真实敏感文档。
5. **后台任务用 FastAPI `BackgroundTasks`**，进程内执行，无队列与失败重试。批量评测与长跑任务在 W8 引入 Redis + worker。
6. **成本统计是粗口径**：输入 token 用 tiktoken 估算，输出按 API 返回值，不包含重试浪费的额度。

---

## 11. 路线图

- **W1（本仓库当前状态）**：底座、CI、公网可访问
- **W2**：文档摄取管道——解析 / 三种切块策略 / 向量化 / 状态机 / 成本埋点
- **W3**：混合检索（BM25 + 向量 + rerank）+ SSE 流式问答 + 引用来源展示 + 拒答机制
- **W4**：LangGraph 审批工作流，`interrupt` 人工确认 + 异常回滚
- **W5**：自建 80–120 条评测集，切块与检索配置两组对比实验 + 部署 + 评测报告
- **W6–W9**：Agent 观测面板——统一事件模型、Vue Flow 图可视化、ECharts 指标看板、断点回放
- **W10 之后**：技术复盘文章，按真实反馈迭代

---

## 12. 常见问题

**Q：`/health` 返回 `"db": "error"`**
A：连接串错误、容器未 healthy、或 Postgres 驱动缺失（必须是 `psycopg[binary]`）。先 `docker compose ps` 看 db 状态。

**Q：表没有被创建出来**
A：`create_all` 只能建「已被导入并注册」的模型。确认 `app/models/__init__.py` 里显式导出了每个模型，且 `init_db()` 在其后执行。

**Q：前端 fetch 报 CORS**
A：开发环境应走 Vite 的 `/api` 代理（同源，不触发 CORS）；若直连后端，检查 `CORS_ORIGINS` 是否包含 `http://localhost:5173`。

**Q：流式输出像一次性返回**
A：Nginx 的 `proxy_buffering` 没关，或链路上有 CDN 缓冲。见第 8 节。

**Q：上传成功但状态一直 `pending`**
A：`BackgroundTasks` 里的异常被吞了。查 `GET /documents/{id}` 返回的 `process_log.failed_at` 与 `traceback` 字段——所有异常都落库，不依赖捞日志。

**Q：CI 绿但本地红，或反之**
A：多半是 `uv.lock` / `package-lock.json` 没提交，或测试依赖装在 dev 组而 CI 用了 `--no-dev`。

**Q：Docker 里连不上数据库（Connection refused）**
A：用了 `localhost` 而不是 Compose 服务名 `db`。

