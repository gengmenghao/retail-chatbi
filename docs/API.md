# API 文档

本文档详细描述零售 ChatBI 的所有 API 接口，包括请求参数、响应格式、错误码和示例。

## 基础信息

- **Base URL**：`http://127.0.0.1:8000`（本地）或你的部署地址
- **认证方式**：HTTP Basic Auth（默认开启，可通过 `AUTH_ENABLED=false` 关闭）
- **数据格式**：JSON（UTF-8 编码）
- **在线文档**：启动服务后访问 `/docs`（Swagger UI）或 `/redoc`（ReDoc）

## 认证

除 `/api/health` 外，所有接口都需要 HTTP Basic Auth 认证。

### 认证方式

在请求头中添加：

```
Authorization: Basic <base64(username:password)>
```

### curl 示例

```bash
curl -u admin:your_password http://127.0.0.1:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"question":"8月净销售额是多少？"}'
```

### Python 示例

```python
import requests

response = requests.post(
    "http://127.0.0.1:8000/api/chat",
    auth=("admin", "your_password"),
    json={"question": "8月净销售额是多少？"}
)
print(response.json())
```

---

## 接口列表

| 接口 | 方法 | 说明 | 认证 |
|------|------|------|------|
| `/` | GET | Web 聊天界面 | 是 |
| `/api/health` | GET | 健康检查 | 否 |
| `/api/chat` | POST | 自然语言提问（核心接口） | 是 |
| `/api/metrics` | GET | 获取支持的指标列表 | 是 |
| `/api/reload_kb` | POST | 重新加载 RAG 知识库 | 是 |
| `/docs` | GET | Swagger UI 文档 | 是 |
| `/redoc` | GET | ReDoc 文档 | 是 |
| `/openapi.json` | GET | OpenAPI 规范 | 是 |

---

## 1. POST /api/chat — 自然语言提问

核心接口，接收用户的自然语言问题，返回 SQL、查询结果和分析报告。

### 请求

**Headers**：
```
Content-Type: application/json
Authorization: Basic <credentials>
```

**Body**：
```json
{
  "question": "8月净销售额是多少？"
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| question | string | 是 | 用户的自然语言问题，长度建议不超过 500 字 |

### 响应

**成功响应（200 OK）**：
```json
{
  "status": "success",
  "sql": "SELECT SUM(order_amount) AS 净销售额 FROM orders WHERE order_date BETWEEN '2026-08-01' AND '2026-08-31'",
  "columns": ["净销售额"],
  "rows": [
    {"净销售额": "36854127.91"}
  ],
  "row_count": 1,
  "report": "### 数据概览\n\n2026年8月净销售额为 **36,854,127.91元**...",
  "answer": "",
  "flow": [
    {
      "node": "intent_parse",
      "message": "意图解析通过：业务取数/分析问题",
      "data": null
    },
    {
      "node": "retrieve_metric",
      "message": "已检索到相关指标口径",
      "data": {"len": 523}
    },
    {
      "node": "generate_sql",
      "message": "已生成 SQL",
      "data": {"sql": "SELECT SUM(order_amount) ..."}
    },
    {
      "node": "execute_sql",
      "message": "查询成功，返回 1 行",
      "data": {"row_count": 1, "columns": ["净销售额"]}
    },
    {
      "node": "check_result",
      "message": "查询成功，继续生成分析报告",
      "data": null
    },
    {
      "node": "generate_report",
      "message": "分析报告生成完成",
      "data": null
    }
  ],
  "error": ""
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| status | string | 执行状态：`success` / `failed` / `blocked` / `success_empty` |
| sql | string | 生成并执行的 SQL 语句 |
| columns | array | 查询结果的列名列表 |
| rows | array | 查询结果的行数据列表，每行为字典（列名→值） |
| row_count | integer | 返回的行数 |
| report | string | 自动生成的分析报告（Markdown 格式） |
| answer | string | 终止性回答（如无数据提示、拦截提示等），正常查询时为空 |
| flow | array | Agent 执行流程记录，用于前端展示和调试 |
| error | string | 错误信息，成功时为空 |

### status 状态说明

| 状态 | 说明 |
|------|------|
| `success` | 查询成功，返回数据和分析报告 |
| `success_empty` | 查询执行成功但无数据 |
| `failed` | 查询失败（SQL 生成失败、执行失败且重试耗尽等） |
| `blocked` | 问题被拦截（非业务问题、安全校验拦截等） |

### flow 节点说明

| 节点 | 说明 |
|------|------|
| `intent_parse` | 意图解析，判断是否业务取数问题 |
| `retrieve_metric` | RAG 检索相关指标口径 |
| `generate_sql` | LLM 生成 SQL |
| `execute_sql` | SQL 安全校验并执行 |
| `check_result` | 检查查询结果，决定后续流程 |
| `regenerate_sql` | SQL 纠错重生成（仅在失败重试时出现） |
| `generate_report` | 生成分析报告 |

### 请求示例

#### 示例1：简单统计查询

```bash
curl -u admin:password -X POST http://127.0.0.1:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"question":"8月净销售额是多少？"}'
```

#### 示例2：分组对比查询

```bash
curl -u admin:password -X POST http://127.0.0.1:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"question":"各品类销售占比排名"}'
```

#### 示例3：复杂业务查询

```bash
curl -u admin:password -X POST http://127.0.0.1:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"question":"定制消费占比超70%的会员有多少人？"}'
```

### 响应示例（失败场景）

```json
{
  "status": "failed",
  "sql": "",
  "columns": [],
  "rows": [],
  "row_count": 0,
  "report": "",
  "answer": "查询被安全校验拦截：检测到危险操作关键字 DROP",
  "flow": [...],
  "error": "检测到危险操作关键字 DROP"
}
```

### 错误响应

**400 Bad Request**：
```json
{
  "detail": "问题不能为空"
}
```

**401 Unauthorized**：
```json
{
  "detail": "需要认证"
}
```

**500 Internal Server Error**：
```json
{
  "detail": "服务异常: ..."
}
```

### 性能说明

- **平均响应时间**：5-15 秒（取决于 LLM 响应速度和 SQL 执行时间）
- **LLM 调用次数**：2-3 次（SQL 生成 + 报告生成，失败时额外增加纠错调用）
- **建议超时设置**：客户端超时建议设置为 60 秒以上

---

## 2. GET /api/health — 健康检查

用于监控系统存活状态，不需要认证。

### 请求

```
GET /api/health
```

### 响应

**200 OK**：
```json
{
  "status": "ok",
  "service": "chatbi"
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| status | string | 服务状态，正常为 `ok` |
| service | string | 服务名称 |

### 示例

```bash
curl http://127.0.0.1:8000/api/health
```

### 监控接入

可接入 Prometheus、Zabbix、阿里云云监控等监控系统：

```bash
# 简单的健康检查脚本
curl -f http://127.0.0.1:8000/api/health > /dev/null && echo "OK" || echo "DOWN"
```

---

## 3. GET /api/metrics — 获取支持的指标列表

返回 RAG 知识库中支持的所有零售指标口径名称。

### 请求

```
GET /api/metrics
```

### 响应

**200 OK**：
```json
{
  "metrics": [
    "净销售额",
    "会员数",
    "会员复购率",
    "客单价",
    "会员等级分布",
    "品类销售占比",
    "门店销售排名",
    "大区/办事处销售对比",
    "优惠券核销率",
    "会员流失率",
    "券类型分析",
    "注册渠道分析",
    "企微好友分析",
    "折扣分析",
    "退货率"
  ],
  "count": 15
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| metrics | array | 支持的指标名称列表 |
| count | integer | 指标总数 |

### 示例

```bash
curl -u admin:password http://127.0.0.1:8000/api/metrics
```

---

## 4. POST /api/reload_kb — 重新加载 RAG 知识库

当 `docs/metrics.md` 指标文档更新后，调用此接口重新构建向量索引，无需重启服务。

### 请求

```
POST /api/reload_kb
```

### 响应

**成功（200 OK）**：
```json
{
  "status": "ok",
  "message": "知识库已重新加载"
}
```

**失败（500 Internal Server Error）**：
```json
{
  "status": "error",
  "message": "错误详情"
}
```

### 示例

```bash
curl -u admin:password -X POST http://127.0.0.1:8000/api/reload_kb
```

### 使用场景

1. 新增指标口径后，更新 `docs/metrics.md`，调用此接口生效
2. 修改现有指标定义后，调用此接口刷新向量索引
3. 排查 RAG 检索问题时，可重新加载确认索引状态

---

## 5. GET / — Web 聊天界面

返回前端单页应用 HTML。

### 请求

```
GET /
```

### 响应

返回 `text/html` 格式的 Web 界面。

### 功能说明

Web 界面提供以下功能：
- 对话式提问输入框
- 快捷问题按钮（内置常用业务问题）
- 展示生成的 SQL（可展开/收起）
- 展示查询结果数据表格
- 展示自动生成的分析报告
- 展示 Agent 执行流程（节点链路）

---

## 6. 错误码汇总

### HTTP 状态码

| 状态码 | 说明 | 常见原因 |
|--------|------|----------|
| 200 | 请求成功 | - |
| 400 | 请求参数错误 | question 为空、JSON 格式错误 |
| 401 | 未认证 | 未提供认证信息或认证失败 |
| 404 | 接口不存在 | URL 路径错误 |
| 422 | 请求体验证失败 | 字段类型错误、缺少必填字段 |
| 500 | 服务器内部错误 | LLM 调用失败、数据库连接失败等 |

### 业务状态码（status 字段）

| 状态 | 说明 | 处理建议 |
|------|------|----------|
| `success` | 查询成功 | 正常展示结果和报告 |
| `success_empty` | 查询成功但无数据 | 提示用户换个问法或调整时间范围 |
| `failed` | 查询失败 | 展示 error 字段的错误信息 |
| `blocked` | 问题被拦截 | 展示 answer 字段的引导提示 |

---

## 7. 限流与配额

当前版本未内置 API 限流，建议通过以下方式控制：

### 7.1 Nginx 限流

```nginx
# 在 http 块中定义限流区域
limit_req_zone $binary_remote_addr zone=chatbi:10m rate=10r/m;

# 在 location 中应用
location /api/chat {
    limit_req zone=chatbi burst=5 nodelay;
    proxy_pass http://127.0.0.1:8000;
}
```

### 7.2 LLM API 配额

注意控制 LLM API 调用次数，避免超额：
- 每次 `/api/chat` 调用约消耗 2-3 次 LLM 请求
- 建议设置每日调用上限（可通过 Nginx 或应用层实现）
- 监控 LLM 服务商控制台的用量和费用

---

## 8. 最佳实践

### 8.1 提问技巧

为了获得更准确的结果，建议提问时包含：
- **明确的时间范围**："8月"、"近30天"、"2026年Q2"
- **明确的指标**："净销售额"、"复购率"、"核销率"
- **明确的维度**："按品类"、"按大区"、"按会员等级"

**好的提问示例**：
- ✅ "8月各大区的净销售额对比"
- ✅ "近30天各会员等级的复购率"
- ✅ "8月各品类销售占比排名前10"

**模糊的提问示例**：
- ❌ "销售怎么样"（缺少时间、指标、维度）
- ❌ "会员情况"（过于宽泛）
- ❌ "帮我分析一下"（没有具体问题）

### 8.2 客户端实现建议

```javascript
// 推荐的前端调用方式
async function askQuestion(question) {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 60000); // 60秒超时

  try {
    const response = await fetch('/api/chat', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': 'Basic ' + btoa('admin:password')
      },
      body: JSON.stringify({ question }),
      signal: controller.signal
    });

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: ${response.statusText}`);
    }

    const data = await response.json();
    return data;
  } catch (error) {
    if (error.name === 'AbortError') {
      throw new Error('请求超时，请稍后重试');
    }
    throw error;
  } finally {
    clearTimeout(timeoutId);
  }
}
```

### 8.3 错误处理建议

```javascript
function handleResponse(data) {
  switch (data.status) {
    case 'success':
      renderResults(data);
      renderReport(data.report);
      break;
    case 'success_empty':
      showMessage('查询成功但未找到相关数据，请尝试换个问法。');
      break;
    case 'failed':
      showError(`查询失败：${data.error || '未知错误'}`);
      break;
    case 'blocked':
      showMessage(data.answer || '该问题暂不支持，请提出业务相关问题。');
      break;
    default:
      showError('未知状态');
  }
}
```

---

## 9. 版本历史

| 版本 | 日期 | 变更说明 |
|------|------|----------|
| v0.1.0 | 2026-08 | 初始版本，支持自然语言提问、SQL生成、RAG指标检索、分析报告 |

---

## 10. 反馈与支持

- **Bug 反馈**：请在 GitHub 提交 Issue，包含请求参数、响应结果、错误信息
- **功能建议**：欢迎提交 Issue 讨论
- **技术咨询**：参考 [ARCHITECTURE.md](ARCHITECTURE.md) 和 [DEPLOYMENT.md](DEPLOYMENT.md)
