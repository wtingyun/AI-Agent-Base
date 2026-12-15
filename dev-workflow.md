# 日常开发流程速查（dev-workflow）

> 一句话链路：**feature 分支随便写 → 本地 curl+页面验证 → 合并前自检全绿 → 里程碑用根 compose 做一次生产验收 → 合并 main 触发云端 → curl 线上健康检查 → 演示完停服务。**
>
> 前提：只有合并/推送到 `main` 才触发部署。Railway 与 Pages 的分支都绑定 `main`，feature 分支随便 push 不消耗额度。

---

## 阶段 1 · 本地开发（每天主战场）

```bash
# 1) 起数据库容器（只需一次，整天开着；应用不进容器，留在宿主机方便热重载）
docker compose -f backend/docker-compose.dev.yml up -d
docker compose -f backend/docker-compose.dev.yml ps
```

**终端 A — 后端**（本地 `.env` 用 localhost，因为应用跑在宿主机）
```bash
cd backend
uv sync                                  # 依赖变了才跑
uv run uvicorn app.main:app --reload --port 8000
# DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/agentdb
```

**终端 B — 前端**
```bash
cd web
npm run dev                              # 5173，代理 /api → localhost:8000
```

**验证习惯：每个接口先 curl 打通，再回页面点**（出问题时能分清前后端）
```bash
curl http://localhost:8000/health
curl -X POST http://localhost:8000/api/xxx -H 'Content-Type: application/json' -d '{...}'
```

**提交（小步、频繁，推 feature 分支不触发部署）**
```bash
git checkout -b feat/xxx
git add -A && git commit -m "feat(ingest): ..."
git push origin feat/xxx
```

---

## 阶段 2 · 合并前自检（防“本地能跑、线上构建失败”）

```bash
cd backend && uv run pytest -q && uv run ruff check .
cd web && npm run type-check && npm run build
```
> `npm run build` 必跑：构建期错误（环境变量缺失、路径别名、external）在 dev 模式看不到。

---

## 阶段 3 · 本地 Docker 生产形态验收（里程碑前做一次，非每天）

```bash
# 先停 dev 的 db，避免 5432 端口冲突
docker compose -f backend/docker-compose.dev.yml down

# 起全套（db + backend + web），模拟生产
docker compose up -d --build
docker compose ps
curl http://localhost:8000/health
docker compose logs -f backend

# 收尾
docker compose down          # 保留数据卷
docker system prune -f       # 清构建残留
```
> 两个坑：① 根 compose 里 backend 连库用服务名 `db:5432`，不是 localhost；② 根 compose 与 dev 是**两个不同数据卷**，验收前先灌测试数据。

---

## 阶段 4 · 更新托管平台

### 这次改动要动云端吗
| 改动 | Railway（后端） | Pages（前端） |
|---|---|---|
| 业务逻辑 / 修 bug | push main 自动部署 | 不涉及 |
| 前端页面 / 交互 | 不涉及 | push main 自动构建 |
| Dockerfile / 依赖 / 启动命令 | 自动重新构建 | 不涉及 |
| 环境变量（DATABASE_URL、API_KEY） | 面板改 + 重启服务 | 面板改 + **重新部署** |
| `VITE_*` 前端变量 | 不涉及 | **必须重新构建才生效**（构建期注入） |
| 新增接口需放行跨域 | 改 CORS 后重新部署 | 不涉及 |

> 两条最常踩：改了环境变量没重新部署 → 线上仍是旧值；`VITE_` 变量只写本地 `.env` → 线上构建读不到。

### Railway
```bash
git checkout main && git merge feat/xxx && git push origin main
```
- 日志出现 `Uvicorn running on 0.0.0.0:$PORT` 即成功。
- 改环境变量：服务页 → Variables → 编辑 → 重启。
- 强制重建：Deployments → Redeploy；止血回退：Rollback；看日志：Logs / `railway logs`。
- 上线后验证：`curl https://你的服务.up.railway.app/health`
- 费用习惯：演示完 stop 服务（注意 Volume/数据库存储可能仍计费）；面板设用量上限 + 邮件提醒。

### Cloudflare Pages
- push main 自动构建（1~2 分钟）。日志：Deployments → 最新 → build output。
- 改环境变量：Settings → Environment variables → 改完 → Deployments → **Retry deployment**（改它不会自动触发）。
- 回退：Rollback。
- 上线后验证：`curl -I https://你的项目.pages.dev/`，再开浏览器 Network 面板看接口/CORS。
- 额度：500 次构建/月、同时仅 1 个构建；别在 main 一天连推十几次。

---

## 阶段 5 · 每日收尾

```bash
# Ctrl+C 关掉终端 A/B 后：
docker compose -f backend/docker-compose.dev.yml stop
git status                     # 确认工作树干净
docker system prune -f         # 每周清一次 Docker 占用
```
> 当天动过云端：确认线上链接按计划在跑或已 stop；在 README 更新版本号 / 演示录屏。

---

## 故障速查
| 现象 | 大概率原因 | 处理 |
|---|---|---|
| 5432 被占用 | dev 与根 compose 同时 up | 先 down 另一个 |
| 后端连不上库 | localhost/服务名用错 | 按运行位置选 `localhost` 或 `db` |
| 线上构建找不到 package.json | Pages Root directory 未填 `web` | 改设置后 Retry |
| 线上页面空白 | 输出目录不是 `dist` | 本地 `npm run build` 确认产物目录 |
| 线上接口 404 / 跨域 | `VITE_API_BASE` 未生效 或 CORS 未放行 | 查 Pages 变量 + 后端 allow_origins |
| 流式变一次性返回 | 代理层缓冲了 SSE | 加 `proxy_buffering off`，返回 Response 勿先 `await text()` |
| 改环境变量没效果 | 未重新部署 | Railway 重启 / Pages Retry |
| 部署后打不开 | 服务被 stop / 健康检查失败 | 面板看 Logs，必要时 Rollback |
