<div align="center">

# 🏪 零售 ChatBI 智能分析 Agent

**基于 LangGraph + FastAPI + RAG 的零售行业自然语言数据分析系统**

<p>
  <img src="https://img.shields.io/badge/Python-3.10+-blue.svg" alt="Python">
  <img src="https://img.shields.io/badge/FastAPI-0.110+-green.svg" alt="FastAPI">
  <img src="https://img.shields.io/badge/LangGraph-0.2+-orange.svg" alt="LangGraph">
  <img src="https://img.shields.io/badge/MySQL-8.0+-blue.svg" alt="MySQL">
  <img src="https://img.shields.io/badge/License-MIT-yellow.svg" alt="License">
</p>

<p>
  <a href="#-功能特性">功能特性</a> •
  <a href="#-技术栈">技术栈</a> •
  <a href="#-架构设计">架构设计</a> •
  <a href="#-快速开始">快速开始</a> •
  <a href="#-api-文档">API文档</a> •
  <a href="#-部署指南">部署</a> •
  <a href="#-常见问题">FAQ</a>
</p>

</div>

---

## 📖 项目简介

零售 ChatBI 是一个面向零售行业的**智能数据分析 Agent**，让业务人员通过自然语言提问即可完成数据查询、指标计算和分析报告生成。系统基于 LangGraph 构建多节点工作流，结合 RAG 指标口径治理与 SQL 安全护栏，实现从"提问"到"可落地业务建议"的端到端自动化。

> **核心价值**：将传统数据分析师 80% 的重复取数、报表整理、口径答疑工作自动化，让业务人员自助完成数据分析。

### ✨ 演示效果

```
用户提问：8月净销售额是多少？
→ 意图解析 → RAG检索指标口径 → 自动生成SQL → 安全校验 → 执行查询
→ 结果：36,854,127.91 元
→ 自动生成分析报告（数据概览 / 关键发现 / 业务建议）
```

---

## 🚀 功能特性

### 🧠 智能问答引擎
- **自然语言转 SQL**：支持中文业务问题自动生成 MySQL 查询语句
- **多轮纠错**：SQL 执行失败时自动将错误信息反馈 LLM 重新生成，最多重试 2 次
- **上下文感知**：结合业务指标口径，生成符合企业统计规范的 SQL

### 📚 RAG 指标口径治理
- **15+ 零售核心指标**：复购率、客单价、核销率、流失率等指标向量化入库
- **口径一致性**：查询时优先检索权威口径，解决 AI 瞎算、口径不一致问题
- **可扩展**：新增指标只需更新 Markdown 文档，自动重建向量索引

### 🛡️ 企业级数据安全
- **只读限制**：SQL 安全校验只允许 SELECT，拦截 DROP/DELETE/UPDATE 等危险操作
- **系统库保护**：禁止访问 information_schema、mysql 等系统库
- **超时控制**：单条 SQL 执行超时 10 秒，防止慢查询拖垮数据库
- **行数限制**：单次查询最多返回 1000 行，防止内存溢出
- **访问认证**：内置 HTTP Basic Auth，保护 API 不被未授权访问

### 🔄 LangGraph 状态机编排
- **7 节点工作流**：意图解析 → RAG 检索 → 生成SQL → 执行 → 检查 → 重试 → 报告
- **条件分支**：根据执行结果自动选择重试或继续
- **循环纠错**：支持 SQL 生成-执行-纠错的闭环
- **可观测性**：完整的流程记录，前端展示每一步执行状态

### 📊 智能分析报告
- **自动归因**：查询后自动完成趋势判断、异常识别、维度拆解
- **业务建议**：基于数据输出可落地的运营建议
- **Markdown 输出**：结构化报告，支持直接复制到周报/月报

### 🎨 开箱即用 Web 界面
- **对话式交互**：类 ChatGPT 的聊天界面
- **SQL 透明化**：展示生成的 SQL，可审计可调试
- **数据表格**：查询结果以表格形式展示
- **快捷问题**：内置常用业务问题，一键提问

---

## 🛠️ 技术栈

| 层级 | 技术 | 版本 | 说明 |
|------|------|------|------|
| **Agent 编排** | LangGraph | ≥0.2 | 状态机工作流，条件分支与循环重试 |
| **后端框架** | FastAPI | ≥0.110 | 异步 Web 框架，自动生成 OpenAPI 文档 |
| **LLM 接入** | OpenAI SDK | ≥1.30 | 兼容 DeepSeek / 豆包 / GPT 等 OpenAI 兼容接口 |
| **向量数据库** | ChromaDB | ≥0.5 | 本地持久化向量存储，内置 Embedding |
| **关系数据库** | MySQL | ≥8.0 | 业务数据存储 |
| **数据处理** | Pandas | ≥2.0 | 数据清洗与导入 |
| **SQL 解析** | sqlparse | ≥0.5 | SQL 语法解析与安全校验 |
| **配置管理** | python-dotenv | ≥1.0 | 环境变量管理 |
| **前端** | 原生 HTML/JS | - | 零依赖单页应用 |

---

## 🏗️ 架构设计

### 系统架构图

```mermaid
graph TB
    subgraph 客户端
        Web[Web 聊天界面]
        API[API 调用方]
    end

    subgraph 接入层
        Auth[HTTP Basic Auth]
        FastAPI[FastAPI 路由层]
    end

    subgraph Agent 层
        Intent[意图解析节点]
        RAG[RAG 指标检索节点]
        GenSQL[SQL 生成节点]
        ExecSQL[SQL 执行节点]
        Check[结果检查节点]
        ReSQL[SQL 纠错节点]
        Report[报告生成节点]
    end

    subgraph 能力层
        LLM[LLM 客户端<br/>DeepSeek/豆包/GPT]
        RAG_KB[(ChromaDB<br/>指标口径知识库)]
        SQL_Safe[SQL 安全校验引擎]
        MySQL[(MySQL<br/>业务数据库)]
    end

    Web --> Auth
    API --> Auth
    Auth --> FastAPI
    FastAPI --> Intent
    Intent --> RAG
    RAG --> GenSQL
    GenSQL --> ExecSQL
    ExecSQL --> Check
    Check -->|失败且未超限| ReSQL
    ReSQL --> ExecSQL
    Check -->|成功/失败耗尽| Report
    Report --> FastAPI

    GenSQL --> LLM
    ReSQL --> LLM
    Report --> LLM
    RAG --> RAG_KB
    ExecSQL --> SQL_Safe
    SQL_Safe --> MySQL
```

### Agent 工作流详情

```mermaid
flowchart TD
    START([开始]) --> Intent[意图解析<br/>判断是否业务取数问题]
    Intent -->|拦截/无关| End_Block[返回引导提示]
    Intent -->|通过| RAG[RAG 指标口径检索<br/>从 ChromaDB 检索相关指标定义]
    RAG --> GenSQL[生成 SQL<br/>LLM + 表结构 + 指标口径]
    GenSQL --> Exec[执行 SQL<br/>安全校验 → MySQL 查询]
    Exec --> Check{结果检查}
    Check -->|执行失败<br/>重试次数 < MAX| ReSQL[纠错重生成<br/>将错误信息反馈 LLM]
    ReSQL --> Exec
    Check -->|执行失败<br/>重试耗尽| End_Fail[返回错误信息]
    Check -->|查询成功但无数据| End_Empty[返回无数据提示]
    Check -->|查询成功| Report[生成分析报告<br/>数据概览 + 关键发现 + 业务建议]
    Report --> END([结束])
```

### 目录结构

```
chatbi/
├── app/                          # 应用主目录
│   ├── main.py                   # FastAPI 入口，路由 + 认证中间件
│   ├── config.py                 # 全局配置，从 .env 读取
│   ├── database.py               # SQL 安全校验 + 执行引擎
│   ├── agent/                    # LangGraph Agent
│   │   ├── state.py              # 状态定义（TypedDict）
│   │   ├── nodes.py              # 7 个节点实现
│   │   └── graph.py              # 图组装 + 条件路由
│   ├── services/
│   │   └── nl2sql.py             # 自然语言转 SQL（含纠错重生成）
│   ├── rag/
│   │   └── knowledge.py          # RAG 指标口径知识库（ChromaDB）
│   ├── llm/
│   │   └── client.py             # LLM 客户端（指数退避重试）
│   └── static/
│       └── index.html            # Web 聊天界面
├── data/
│   ├── schema.sql                # 建表语句
│   ├── table_schema.md           # 表结构说明（NL2SQL 的 schema 参考）
│   └── seed_data.py              # 模拟数据生成脚本
├── docs/
│   ├── metrics.md                # 15+ 零售指标口径（RAG 知识源）
│   ├── ARCHITECTURE.md           # 架构详解
│   ├── DEPLOYMENT.md             # 部署指南
│   └── API.md                    # API 详细文档
├── scripts/
│   ├── import_real_data.py       # 真实数据导入脚本
│   ├── test_local.py             # 本地无 LLM 测试
│   ├── test_llm.py               # LLM + NL2SQL 测试
│   └── test_full_chain.py        # 完整链路测试
├── Dockerfile                    # Docker 镜像构建
├── docker-compose.yml            # Docker Compose 编排
├── .env.example                  # 环境变量模板
├── .gitignore
├── requirements.txt              # Python 依赖
├── LICENSE                       # MIT 许可证
└── README.md                     # 项目说明（本文件）
```

---

## ⚡ 快速开始

### 环境要求

- Python ≥ 3.10
- MySQL ≥ 8.0
- LLM API Key（DeepSeek / 豆包 / OpenAI 兼容接口）

### 1. 克隆项目

```bash
git clone https://github.com/your-username/chatbi.git
cd chatbi
```

### 2. 创建虚拟环境并安装依赖

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/Mac
source .venv/bin/activate

pip install -r requirements.txt
```

### 3. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env` 文件，填入你的配置：

```env
# MySQL
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=chatbi

# LLM（以 DeepSeek 为例）
LLM_BASE_URL=https://api.deepseek.com
LLM_API_KEY=sk-your-api-key
LLM_MODEL=deepseek-chat

# 访问认证
AUTH_ENABLED=true
AUTH_USER=admin
AUTH_PASSWORD=your_password
```

### 4. 初始化数据库

```bash
# 建表
mysql -u root -p < data/schema.sql

# 生成模拟数据（可选，用于快速体验）
python data/seed_data.py

# 或导入真实数据（需修改脚本中的文件路径）
python scripts/import_real_data.py
```

### 5. 启动服务

```bash
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### 6. 访问应用

浏览器打开：**http://127.0.0.1:8000**

输入认证密码后即可开始提问。

### 支持的 LLM 模型

本项目兼容所有 OpenAI 格式的 API 接口：

| 服务商 | BASE_URL | MODEL 示例 |
|--------|----------|------------|
| DeepSeek | `https://api.deepseek.com` | `deepseek-chat` |
| 豆包（火山方舟） | `https://ark.cn-beijing.volces.com/api/v3` | 接入点 ID |
| OpenAI | `https://api.openai.com/v1` | `gpt-4o-mini` |
| 通义千问 | `https://dashscope.aliyuncs.com/compatible-mode/v1` | `qwen-plus` |
| 本地 Ollama | `http://localhost:11434/v1` | `qwen2.5:7b` |

---

## 📡 API 文档

启动服务后访问 **http://127.0.0.1:8000/docs** 查看自动生成的 Swagger 文档。

### 核心接口

#### POST /api/chat — 自然语言提问

**请求体：**
```json
{
  "question": "8月净销售额是多少？"
}
```

**响应体：**
```json
{
  "status": "success",
  "sql": "SELECT SUM(order_amount) AS 净销售额 FROM orders WHERE order_date BETWEEN '2026-08-01' AND '2026-08-31'",
  "columns": ["净销售额"],
  "rows": [{"净销售额": "36854127.91"}],
  "row_count": 1,
  "report": "### 数据概览\n2026年8月净销售额为 **36,854,127.91元**...",
  "flow": [
    {"node": "intent_parse", "message": "意图解析通过"},
    {"node": "retrieve_metric", "message": "已检索到相关指标口径"},
    {"node": "generate_sql", "message": "已生成 SQL"},
    {"node": "execute_sql", "message": "查询成功，返回 1 行"},
    {"node": "check_result", "message": "查询成功，继续生成分析报告"},
    {"node": "generate_report", "message": "分析报告生成完成"}
  ],
  "error": ""
}
```

#### GET /api/health — 健康检查

```json
{"status": "ok", "service": "chatbi"}
```

#### GET /api/metrics — 支持的指标列表

```json
{
  "metrics": ["净销售额", "会员复购率", "客单价", "优惠券核销率", "..."],
  "count": 15
}
```

#### POST /api/reload_kb — 重新加载 RAG 知识库

```json
{"status": "ok", "message": "知识库已重新加载"}
```

更多 API 详情请参考 [docs/API.md](docs/API.md)。

---

## 🔒 数据安全设计

### SQL 安全校验五层防护

| 层级 | 防护措施 | 说明 |
|------|----------|------|
| 1 | 只读限制 | 只允许 SELECT 语句开头 |
| 2 | 关键字黑名单 | 拦截 DROP/DELETE/UPDATE/INSERT/ALTER/TRUNCATE/CREATE 等 |
| 3 | 系统库保护 | 禁止访问 information_schema/mysql/performance_schema/sys |
| 4 | 注释清理 | 移除 SQL 中的注释，防止注入攻击 |
| 5 | 执行限制 | 超时 10 秒 + 最多返回 1000 行 |

### 访问控制

- **HTTP Basic Auth**：所有页面和 API 默认开启认证
- **健康检查放行**：`/api/health` 不需要认证，方便监控
- **可配置开关**：通过 `AUTH_ENABLED` 环境变量控制

### 密钥管理

- API Key 存储在 `.env` 文件中，不提交到 Git
- `.gitignore` 已排除 `.env` 和 `data/chroma_db/`
- 生产环境建议使用密钥管理服务（如 AWS Secrets Manager、HashiCorp Vault）

---

## 🚢 部署指南

### 本地部署

见 [快速开始](#快速开始) 章节。

### Docker 部署

```bash
# 构建并启动
docker-compose up -d

# 查看日志
docker-compose logs -f

# 停止
docker-compose down
```

Docker Compose 会自动启动 MySQL + ChatBI 服务。

### 云服务器部署

详细步骤请参考 [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)，包含：
- 阿里云/腾讯云轻量服务器部署
- Nginx 反向代理配置
- 域名绑定与 HTTPS
- 系统服务配置（systemd）

### 内网穿透（快速演示）

使用 cpolar / ngrok 将本地服务映射到公网，适合面试演示：

```bash
# 启动 ChatBI
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# 新开终端，启动 cpolar
cpolar http 8000
```

获取公网地址后即可在外网访问。

---

## 📊 支持的业务问题示例

### 销售分析
- 8月净销售额是多少？
- 各品类销售占比排名
- 各大区的净销售额对比
- 门店销售排名前10
- 近6个月每月销售趋势

### 会员分析
- 会员等级分布情况
- 各会员等级的复购率对比
- 金卡会员的客单价是多少？
- 近30天新增会员数
- 企微好友和非企微好友的消费对比
- 近90天会员流失情况

### 商品分析
- 哪个品类销售额最高？
- 西装和衬衫的销售对比
- 各品类退货率对比
- 定制消费占比超70%的会员有多少人？

### 优惠券分析
- 优惠券整体核销率是多少？
- 贵宾券使用情况统计
- 生日券的发放和核销情况
- 各类型券的带动销售额对比
- 盲盒券的纳新效果分析

---

## ❓ 常见问题

### Q: 支持哪些数据库？
A: 当前版本支持 MySQL 8.0+。PostgreSQL / ClickHouse 等可通过修改 `database.py` 中的连接和方言适配。

### Q: 可以接入企业内部数据吗？
A: 可以。只需将企业数据导入 MySQL 并更新 `data/table_schema.md` 中的表结构说明，NL2SQL 会自动适配新的表结构。

### Q: LLM 生成的 SQL 不准确怎么办？
A: 系统内置了自动纠错机制（最多重试2次），同时可以通过以下方式提升准确性：
1. 完善 `data/table_schema.md` 中的表结构和字段说明
2. 在 `docs/metrics.md` 中补充更多指标口径
3. 更换更强的 LLM 模型（如 GPT-4o、Claude 3.5）

### Q: 数据量大了查询慢怎么办？
A: 可以通过以下方式优化：
1. 为常用查询字段建索引（已在建表语句中预设）
2. 调整 `SQL_TIMEOUT` 配置
3. 对大表做分区或预聚合
4. 使用只读从库分离查询流量

### Q: 如何添加新的指标口径？
A: 编辑 `docs/metrics.md`，按现有格式添加新指标，然后调用 `POST /api/reload_kb` 重新加载知识库即可。

更多 FAQ 请参考 [docs/FAQ.md](docs/FAQ.md)。

---

## 🤝 贡献指南

欢迎提交 Issue 和 Pull Request！

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

### 代码规范
- 遵循 PEP 8 代码风格
- 所有函数和类需有文档字符串
- 提交信息使用 Conventional Commits 规范

---

## 📄 许可证

本项目基于 [MIT License](LICENSE) 开源。

---

## 🙏 致谢

- [LangGraph](https://github.com/langchain-ai/langgraph) — Agent 编排框架
- [FastAPI](https://github.com/tiangolo/fastapi) — 高性能 Web 框架
- [ChromaDB](https://github.com/chroma-core/chroma) — 向量数据库
- [DeepSeek](https://www.deepseek.com/) — 大语言模型

---

<div align="center">

**如果这个项目对你有帮助，欢迎给个 ⭐ Star！**

</div>
