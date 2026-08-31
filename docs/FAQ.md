# 常见问题（FAQ）

本文档汇总了零售 ChatBI 使用过程中的常见问题和解决方案。

## 目录

- [安装与部署](#安装与部署)
- [LLM 相关](#llm-相关)
- [数据库相关](#数据库相关)
- [SQL 生成与执行](#sql-生成与执行)
- [RAG 与指标口径](#rag-与指标口径)
- [性能与优化](#性能与优化)
- [安全与合规](#安全与合规)
- [功能扩展](#功能扩展)
- [其他](#其他)

---

## 安装与部署

### Q: 安装依赖时 chromadb 安装失败怎么办？

**A**：chromadb 依赖较多，常见问题和解决方案：

1. **网络问题**：使用国内镜像源
   ```bash
   pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
   ```

2. **缺少编译工具**：Windows 需要安装 Visual C++ Build Tools
   - 下载：https://visualstudio.microsoft.com/visual-cpp-build-tools/
   - 安装时勾选 "C++ 桌面开发"

3. **Python 版本不兼容**：确保 Python ≥ 3.10，chromadb 对 3.9 及以下版本支持有限

### Q: 启动服务时报错 `ModuleNotFoundError: No module named 'app'`？

**A**：确保在项目根目录下启动服务，并且虚拟环境已激活：

```bash
cd /path/to/chatbi  # 项目根目录
source .venv/bin/activate  # 或 Windows: .venv\Scripts\activate
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### Q: Docker 部署时 ChatBI 连不上 MySQL？

**A**：检查以下几点：

1. **使用 docker-compose 时**：`.env` 中的 `DB_HOST` 应设为 `mysql`（docker-compose 服务名），而非 `127.0.0.1`
2. **使用外部 MySQL 时**：确保 MySQL 允许远程访问，并且防火墙开放了 3306 端口
3. **网络模式**：如果 ChatBI 容器和 MySQL 不在同一网络，需要使用 `--network` 参数或 host.docker.internal

### Q: 云服务器部署后外网访问不了？

**A**：按以下顺序排查：

1. **服务是否启动**：`curl http://127.0.0.1:8000/api/health` 本地测试
2. **防火墙**：`sudo ufw status` 检查是否开放了 80/443 端口
3. **云安全组**：登录阿里云/腾讯云控制台，检查安全组是否开放了对应端口
4. **Nginx 配置**：检查 Nginx 反向代理配置是否正确，`sudo nginx -t` 测试配置
5. **服务绑定地址**：确保 uvicorn 绑定 `0.0.0.0` 而非 `127.0.0.1`（如果不经过 Nginx）

---

## LLM 相关

### Q: 支持哪些 LLM 模型？

**A**：本项目兼容所有 OpenAI 格式的 API 接口，包括但不限于：

| 服务商 | BASE_URL | 推荐模型 |
|--------|----------|----------|
| DeepSeek | `https://api.deepseek.com` | `deepseek-chat` |
| 豆包（火山方舟） | `https://ark.cn-beijing.volces.com/api/v3` | 接入点 ID |
| OpenAI | `https://api.openai.com/v1` | `gpt-4o-mini` / `gpt-4o` |
| 通义千问 | `https://dashscope.aliyuncs.com/compatible-mode/v1` | `qwen-plus` |
| 智谱 GLM | `https://open.bigmodel.cn/api/paas/v4` | `glm-4-flash` |
| 本地 Ollama | `http://localhost:11434/v1` | `qwen2.5:7b` |

只需修改 `.env` 中的 `LLM_BASE_URL`、`LLM_API_KEY`、`LLM_MODEL` 即可切换。

### Q: LLM 调用报 401 错误（认证失败）？

**A**：检查以下几点：

1. **API Key 是否正确**：确认 `.env` 中的 `LLM_API_KEY` 没有多余空格或换行
2. **API Key 是否过期/被禁用**：登录 LLM 服务商控制台检查 Key 状态
3. **BASE_URL 是否正确**：不同服务商的 BASE_URL 不同，确认没有写错
4. **模型名称是否正确**：确认 `LLM_MODEL` 与服务商支持的模型名称一致

### Q: LLM 调用报 429 错误（限流）？

**A**：429 表示 API 调用频率超限或额度用完：

1. **检查额度**：登录 LLM 服务商控制台查看账户余额和用量
2. **降低并发**：如果有多个请求同时发起，增加间隔时间
3. **系统已内置重试**：LLM 客户端有指数退避重试机制（最多3次），偶尔的 429 会自动重试
4. **升级套餐**：如果频繁触发限流，考虑升级 API 套餐

### Q: 哪个模型效果最好？

**A**：根据实际测试，SQL 生成效果排序：

1. **GPT-4o / Claude 3.5**：效果最好，复杂 SQL 准确率高，但成本高
2. **DeepSeek-V3**：性价比最高，SQL 生成准确率不错，成本低
3. **豆包 Pro / 通义千问 Plus**：中文理解好，效果中等
4. **GPT-4o-mini / DeepSeek-Chat**：速度快，成本低，简单查询够用，复杂查询可能出错

**建议**：日常使用和演示用 DeepSeek-Chat（成本低），生产环境复杂查询用更强的模型。

### Q: 可以用本地模型吗？

**A**：可以，使用 Ollama 运行本地模型：

```bash
# 1. 安装 Ollama：https://ollama.com/
# 2. 拉取模型
ollama pull qwen2.5:7b

# 3. 修改 .env
LLM_BASE_URL=http://localhost:11434/v1
LLM_API_KEY=ollama  # 任意值
LLM_MODEL=qwen2.5:7b
```

**注意**：本地 7B 模型的 SQL 生成能力有限，建议至少用 14B 以上模型，或者使用量化版本。

---

## 数据库相关

### Q: 支持 PostgreSQL 吗？

**A**：当前版本主要针对 MySQL 优化，PostgreSQL 需要以下修改：

1. 修改 `app/database.py` 中的连接方式（使用 psycopg2 或 asyncpg）
2. 修改 SQL 方言差异（如 `LIMIT` 语法、日期函数、字符串拼接等）
3. 更新 `data/table_schema.md` 中的表结构说明
4. 修改 `docs/metrics.md` 中的示例 SQL

**建议**：如果主要使用 PostgreSQL，可以 fork 项目后适配，核心的 Agent 工作流和 RAG 逻辑不需要改动。

### Q: 数据量大了查询慢怎么办？

**A**：按以下顺序优化：

1. **加索引**：确保常用查询字段已建索引（建表语句中已预设常用索引）
   ```sql
   -- 查看慢查询
   SHOW VARIABLES LIKE 'slow_query_log';
   -- 分析执行计划
   EXPLAIN SELECT ...;
   ```

2. **调整超时**：如果确实是复杂查询，可适当调大 `SQL_TIMEOUT`（默认10秒）

3. **预聚合**：对高频查询做预计算表，定时刷新
   ```sql
   CREATE TABLE daily_sales_summary AS
   SELECT order_date, store_id, SUM(order_amount) AS total
   FROM orders GROUP BY order_date, store_id;
   ```

4. **读写分离**：使用只读从库承担查询流量

5. **数据归档**：将历史数据归档到冷存储，只保留近期热数据在主库

### Q: 如何导入自己的业务数据？

**A**：有两种方式：

**方式1：修改导入脚本（推荐）**
1. 参考 `scripts/import_real_data.py` 的结构
2. 修改文件路径和字段映射
3. 运行脚本导入

**方式2：直接用 SQL 导入**
1. 将数据导出为 CSV
2. 使用 `LOAD DATA INFILE` 或 MySQL Workbench 导入
3. 确保表结构与 `data/schema.sql` 一致

**导入后必须做的事**：
1. 更新 `data/table_schema.md` 中的表结构说明（如果字段有变化）
2. 在 `docs/metrics.md` 中补充相关指标口径
3. 调用 `POST /api/reload_kb` 重新加载 RAG 知识库

### Q: MySQL 连接报错 `Access denied for user`？

**A**：检查以下几点：

1. **用户名密码是否正确**：确认 `.env` 中的 `DB_USER` 和 `DB_PASSWORD`
2. **用户权限**：确认用户有目标数据库的访问权限
   ```sql
   GRANT ALL PRIVILEGES ON chatbi.* TO 'user'@'localhost';
   FLUSH PRIVILEGES;
   ```
3. **主机限制**：MySQL 用户可能限制了连接来源 IP，`'user'@'localhost'` 只能本地连接
4. **认证插件**：MySQL 8.0 默认使用 `caching_sha2_password`，旧版客户端可能不支持，可改为 `mysql_native_password`

---

## SQL 生成与执行

### Q: LLM 生成的 SQL 不准确怎么办？

**A**：按以下方式提升准确性：

1. **完善表结构说明**：`data/table_schema.md` 越详细，LLM 生成的 SQL 越准确。包括：
   - 每个字段的含义和取值范围
   - 表之间的关联关系
   - 常见的业务规则和注意事项
   - 示例 SQL

2. **补充指标口径**：在 `docs/metrics.md` 中详细定义每个指标的计算公式，RAG 会自动检索注入

3. **优化提问方式**：提问时包含明确的时间范围、指标、维度
   - ✅ "8月各大区的净销售额对比"
   - ❌ "销售怎么样"

4. **更换更强的模型**：复杂查询用 GPT-4o / Claude 3.5 等强模型

5. **Few-shot 示例**：在 Prompt 中加入更多正确的 SQL 示例（当前已在 table_schema.md 中提供部分示例）

### Q: SQL 执行报错后会自动重试吗？

**A**：会的。系统内置了自动纠错机制：

1. SQL 执行失败后，将错误信息（如 `Unknown column 'xxx'`）反馈给 LLM
2. LLM 分析错误原因并重新生成 SQL
3. 最多重试 2 次（可通过 `MAX_SQL_RETRY` 配置）
4. 重试耗尽后返回错误信息

**注意**：安全校验拦截的错误（如检测到 DROP）不会重试，因为这是故意拦截的。

### Q: 为什么有些查询返回的行数被限制了？

**A**：系统有两层行数限制：

1. **SQL 层面**：如果 LLM 生成的 SQL 没有 LIMIT，系统会自动追加 `LIMIT 1000`
2. **报告层面**：生成分析报告时，最多展示 50 行数据给 LLM（防止 Prompt 过长）

**这是故意设计的**，原因：
- 防止大结果集导致内存溢出
- 防止 LLM Prompt 过长增加成本和延迟
- 统计/聚合类查询本身结果行数就少，不需要大量明细

**如果需要更多数据**：
- 调整 `.env` 中的 `MAX_ROWS`（默认1000）
- 修改 `app/agent/nodes.py` 中 `_format_result_for_llm` 的行数限制（默认50）

### Q: 可以执行多表关联查询吗？

**A**：可以。LLM 会根据 `data/table_schema.md` 中的表关联说明自动生成 JOIN 查询。

系统支持的关联关系（以零售场景为例）：
- orders.member_id → members.member_id
- orders.store_id → stores.store_id
- orders.category → products.category
- coupons.member_id → members.member_id
- members.store_id → stores.store_id

**提示**：在 `data/table_schema.md` 中明确写清表关联关系，LLM 生成多表查询的准确率会大幅提升。

---

## RAG 与指标口径

### Q: RAG 检索不到相关指标怎么办？

**A**：按以下方式排查和优化：

1. **确认知识库已加载**：调用 `GET /api/metrics` 查看支持的指标列表
2. **重新加载知识库**：调用 `POST /api/reload_kb` 重新构建向量索引
3. **补充指标文档**：在 `docs/metrics.md` 中添加相关指标的详细定义
4. **优化指标描述**：每个指标包含定义、计算公式、数据来源、注意事项、示例SQL，描述越详细检索越准确
5. **更换 Embedding 模型**：当前使用 ChromaDB 内置的 all-MiniLM-L6-v2，对中文支持有限，可更换为中文专用模型（如 bge-small-zh）

### Q: 如何添加新的指标口径？

**A**：三步完成：

1. **编辑指标文档**：在 `docs/metrics.md` 中按现有格式添加新指标
   ```markdown
   ## 指标 16：新指标名称

   - **定义**：一句话说明
   - **计算公式**：明确的公式
   - **数据来源**：涉及的表和字段
   - **注意事项**：容易出错的地方
   - **示例 SQL**：参考查询
   ```

2. **重新加载知识库**：
   ```bash
   curl -u admin:password -X POST http://127.0.0.1:8000/api/reload_kb
   ```

3. **测试验证**：提问相关问题，确认 RAG 能检索到新指标

### Q: RAG 会增加多少延迟和成本？

**A**：RAG 的开销很小：

- **延迟**：本地 ChromaDB 检索 < 100ms，对整体响应时间（5-15秒）影响可忽略
- **成本**：使用本地 Embedding 模型，不产生 API 调用费用，零成本
- **Token 消耗**：检索到的指标口径会注入 SQL 生成 Prompt，增加约 500-1000 tokens，成本约 0.001 元/次

**收益远大于成本**：RAG 显著提升 SQL 生成的口径准确性，减少因口径错误导致的重试，反而可能降低整体 token 消耗。

### Q: 可以用其他向量数据库吗（Milvus/Qdrant）？

**A**：可以。当前使用 ChromaDB 是因为：
- 嵌入式部署，零运维成本
- 数据量小（15+ 指标），完全够用

如果需要大规模向量检索（百万级以上），可以迁移到 Milvus/Qdrant：
1. 修改 `app/rag/knowledge.py` 中的向量数据库连接
2. 保持接口不变（`search_metrics`、`reload` 等函数）
3. Agent 工作流不需要改动

---

## 性能与优化

### Q: 每次提问响应很慢（10秒以上），正常吗？

**A**：基本正常。响应时间主要由 LLM 调用决定：

| 阶段 | 耗时 | 说明 |
|------|------|------|
| 意图解析 | < 10ms | 规则化，不调用 LLM |
| RAG 检索 | < 100ms | 本地向量检索 |
| SQL 生成 | 2-5秒 | 1次 LLM 调用 |
| SQL 执行 | < 1秒 | MySQL 查询 |
| 报告生成 | 3-8秒 | 1次 LLM 调用（生成较长文本） |
| **总计** | **5-15秒** | |

**优化建议**：
1. 使用更快的模型（如 GPT-4o-mini、DeepSeek-Chat）
2. 减少报告长度（修改 Prompt 要求更简洁的报告）
3. 对高频问题做缓存（相同问题直接返回缓存结果）
4. 使用流式输出（SSE），让用户先看到 SQL 和数据，再等报告生成

### Q: 内存占用很高，正常吗？

**A**：基本正常。主要内存消耗：

| 组件 | 内存占用 | 说明 |
|------|----------|------|
| Python + FastAPI | ~100MB | 基础运行时 |
| ChromaDB + Embedding 模型 | ~500MB | all-MiniLM-L6-v2 模型加载到内存 |
| Pandas / 数据处理 | ~100-500MB | 取决于数据量 |
| **总计** | **~1-2GB** | |

**优化建议**：
1. 如果内存紧张，可以使用更小的 Embedding 模型或调用 API 版 Embedding
2. 数据量大时，避免一次性加载全部数据到内存，分批处理
3. 使用 Docker 部署时设置内存限制：`docker run -m 2g ...`

### Q: 支持并发请求吗？

**A**：支持。FastAPI 基于 ASGI 异步框架，uvicorn 支持多 Worker：

```bash
# 多 Worker 启动（Worker 数 = CPU核心数 * 2 + 1）
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 5
```

**注意事项**：
1. 每个 Worker 会独立加载 ChromaDB 模型和建立数据库连接，内存占用会增加
2. LLM API 调用是并发的，注意 API 限流和费用
3. 建议生产环境使用 Nginx 做负载均衡，配合多 Worker 或多实例

### Q: 如何对高频问题做缓存？

**A**：当前版本未内置缓存，可通过以下方式实现：

1. **应用层缓存**：在 `app/agent/graph.py` 的 `run_agent` 函数前加缓存装饰器
   ```python
   from functools import lru_cache

   # 注意：lru_cache 不适合直接缓存包含不可变参数的函数
   # 建议使用 Redis 等外部缓存
   ```

2. **Redis 缓存**：对相同问题的结果做缓存，设置 TTL（如1小时）
3. **SQL 结果缓存**：对生成的 SQL 和查询结果做缓存，相同 SQL 直接返回结果

**建议**：演示环境不需要缓存，生产环境如果 QPS 较高再考虑加缓存。

---

## 安全与合规

### Q: SQL 安全校验能被绕过吗？

**A**：当前的五层防护能拦截绝大多数攻击，但不能保证 100% 安全：

**已防护的攻击**：
- DROP/DELETE/UPDATE 等写操作
- 系统库访问（information_schema 等）
- 注释注入
- 慢查询（超时控制）
- 大结果集（行数限制）

**潜在风险**：
- 复杂的 SQL 注入绕过（如编码混淆）
- 利用 MySQL 特性的侧信道攻击
- 权限提升（如果数据库账号权限过高）

**纵深防御建议**：
1. **数据库只读账号**：生产环境使用只有 SELECT 权限的数据库账号
2. **网络隔离**：数据库不暴露公网，只允许应用服务器访问
3. **审计日志**：记录所有 SQL 查询，便于事后审计
4. **定期安全评估**：定期检查安全校验逻辑，更新黑名单

### Q: 数据上传到云端安全吗？

**A**：取决于数据敏感程度和云服务商的合规能力：

**风险点**：
1. **数据泄露**：云数据库可能被攻击或内部人员访问
2. **合规风险**：个人信息（会员手机号、姓名等）受《个人信息保护法》约束
3. **数据出境**：如果使用境外云服务或境外 LLM API，可能涉及数据出境合规

**建议**：
1. **脱敏处理**：上线前对敏感数据做脱敏（手机号、姓名、身份证号等）
2. **使用国内云服务**：阿里云/腾讯云等国内服务商，符合数据本地化要求
3. **加密存储**：数据库启用透明数据加密（TDE）
4. **访问控制**：严格控制数据库访问权限，开启审计日志
5. **LLM API 选择**：使用国内 LLM 服务（DeepSeek/豆包/通义），避免数据出境

**演示环境**：如果只是面试演示，建议使用脱敏数据或模拟数据，不使用真实业务数据。

### Q: API Key 会泄露吗？

**A**：按以下方式保护 API Key：

1. **不硬编码**：API Key 存储在 `.env` 文件中，不写在代码里
2. **不提交 Git**：`.gitignore` 已排除 `.env` 文件
3. **服务端存储**：API Key 只在服务端使用，不会返回给前端
4. **访问认证**：开启 HTTP Basic Auth，防止未授权访问调用 API
5. **生产环境**：使用密钥管理服务（如阿里云 KMS、HashiCorp Vault），不直接存储在文件中

**检查清单**：
- [ ] `.env` 在 `.gitignore` 中
- [ ] 代码中没有硬编码的 API Key
- [ ] Git 历史中没有泄露的 API Key（`git log -p | grep sk-`）
- [ ] 已开启访问认证
- [ ] API Key 已设置使用限额和告警

### Q: 可以关闭访问认证吗？

**A**：可以，但不建议。修改 `.env`：

```env
AUTH_ENABLED=false
```

**关闭认证的风险**：
1. 任何人都可以调用你的 API，消耗 LLM API 额度（烧钱）
2. 可能被恶意调用，尝试 SQL 注入等攻击
3. 数据可能被未授权访问

**仅在以下情况关闭认证**：
- 纯本地开发测试
- 已通过其他方式（如 VPN、内网隔离）保护访问
- 演示环境且使用脱敏/模拟数据

---

## 功能扩展

### Q: 可以支持多轮对话吗？

**A**：当前版本是单轮问答，不支持上下文追问。如需多轮对话，需要以下修改：

1. **状态管理**：添加会话 ID 和历史消息存储（可用 Redis 或数据库）
2. **上下文注入**：将历史对话注入 LLM Prompt
3. **追问理解**：LLM 需要理解"它呢""环比怎么样"等指代性问题
4. **前端改造**：前端需要维护会话状态和消息列表

**建议**：多轮对话会增加系统复杂度和 token 消耗，如果核心需求是数据分析，单轮问答已足够。可以作为 v2.0 的功能。

### Q: 可以生成图表吗？

**A**：当前版本只生成数据表格和文字报告。如需图表，可以：

1. **前端渲染**：前端根据返回的 `columns` 和 `rows` 数据，使用 ECharts/Chart.js 自动渲染图表
2. **LLM 生成图表配置**：让 LLM 根据数据生成 ECharts 配置，前端直接渲染
3. **图片生成**：使用 Python（matplotlib/plotly）在服务端生成图表图片，返回给前端

**建议**：方案1（前端自动渲染）最简单，根据数据类型自动选择柱状图/折线图/饼图。

### Q: 可以导出查询结果吗？

**A**：可以扩展。当前版本返回 JSON 格式数据，前端可以：

1. **导出 CSV**：前端将 `rows` 数据转换为 CSV 格式下载
2. **导出 Excel**：使用 SheetJS（xlsx库）在前端生成 Excel 文件
3. **服务端导出**：添加 `/api/export` 接口，服务端生成文件下载

**建议**：前端导出 CSV/Excel 最简单，不需要修改后端。

### Q: 可以接入企业内部系统吗？

**A**：可以。系统提供 REST API，可以方便地集成到企业内部系统：

1. **企业微信/钉钉机器人**：用户在企微/钉钉中提问，机器人调用 API 返回结果
2. **BI 系统集成**：将 ChatBI 作为现有 BI 系统的智能问答模块
3. **内部门户嵌入**：通过 iframe 嵌入企业内部门户
4. **低代码平台集成**：在宜搭/简道云等低代码平台中调用 API

**集成示例（企业微信机器人）**：
```python
# 接收企微消息 → 调用 ChatBI API → 返回结果到企微
@app.route('/wecom/webhook', methods=['POST'])
def wecom_webhook():
    question = request.json['text']['content']
    result = requests.post(
        'http://chatbi:8000/api/chat',
        auth=('admin', 'password'),
        json={'question': question}
    ).json()
    return {'msgtype': 'text', 'text': {'content': result['report']}}
```

---

## 其他

### Q: 这个项目和市面上的 ChatBI 产品有什么区别？

**A**：与商业 ChatBI 产品（如 ChatBI、Tableau GPT、Power BI Copilot）相比：

| 维度 | 本项目 | 商业产品 |
|------|--------|----------|
| 成本 | 开源免费，只需 LLM API 费用 | 按席位/用量收费，价格较高 |
| 可定制性 | 完全开源，可深度定制 | 闭源，定制能力有限 |
| 数据安全 | 本地部署，数据不出内网 | SaaS 版数据上云，私有化部署成本高 |
| 功能覆盖 | 核心问答 + 报告生成 | 完整 BI 功能（仪表盘、报表、权限等） |
| 数据源 | MySQL（可扩展） | 支持数十种数据源 |
| 适用场景 | 中小企业/团队快速落地、技术学习 | 大型企业完整 BI 需求 |

**核心优势**：轻量、可定制、数据安全、成本低，适合作为企业 AI 应用落地的起点或技术学习项目。

### Q: 这个项目适合写进简历吗？

**A**：非常适合，尤其是以下岗位：

1. **AI 应用工程师 / Agent 开发工程师**：突出 LangGraph 编排、RAG、工程化能力
2. **数据分析师（AI 方向）**：突出业务理解 + AI 工具落地能力
3. **数据工程师**：突出数据建模、SQL 安全、数据链路能力
4. **全栈开发工程师**：突出 FastAPI + 前端 + 数据库全栈能力

**简历写法建议**：
- 放在「个人项目」板块，不要混进工作经历
- 突出技术深度（LangGraph 状态机、SQL 五层安全防护、RAG 口径治理）
- 给出 GitHub 链接和在线演示地址
- 准备好面试问答（架构设计、技术选型、遇到的问题和解决方案）

### Q: 如何参与贡献？

**A**：欢迎贡献！

1. **提交 Issue**：报告 Bug 或提出功能建议
2. **提交 PR**：Fork 项目，修改后提交 Pull Request
3. **文档改进**：完善文档、翻译、添加示例
4. **代码贡献**：修复 Bug、添加新功能、优化性能

**贡献规范**：
- 遵循 PEP 8 代码风格
- 所有函数和类需有文档字符串
- 提交信息使用 Conventional Commits 规范
- 新功能需添加测试和文档

### Q: 项目会持续维护吗？

**A**：这是一个开源学习项目，欢迎社区贡献。核心功能已稳定，后续可能的演进方向：

- 多轮对话支持
- 图表自动生成
- 更多数据源支持（PostgreSQL、ClickHouse、Excel 等）
- 多租户支持
- 流式输出（SSE）
- 更完善的前端界面
- 插件系统（支持自定义指标、自定义数据源）

**如果你觉得这个项目有帮助，欢迎给个 ⭐ Star！**

---

## 反馈

如果以上 FAQ 没有解决你的问题，请：

1. 先搜索现有 Issue：https://github.com/your-username/chatbi/issues
2. 没有找到答案的话，提交新 Issue，包含：
   - 问题描述
   - 复现步骤
   - 期望结果
   - 实际结果
   - 环境信息（OS、Python 版本、依赖版本）
   - 相关日志或截图

我们会尽快回复和处理。
