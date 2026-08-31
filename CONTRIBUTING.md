# 贡献指南

感谢你对零售 ChatBI 项目的关注和贡献！本文档描述了如何参与项目贡献。

## 目录

- [行为准则](#行为准则)
- [如何贡献](#如何贡献)
- [开发环境搭建](#开发环境搭建)
- [代码规范](#代码规范)
- [提交规范](#提交规范)
- [Pull Request 流程](#pull-request-流程)
- [报告 Bug](#报告-bug)
- [功能建议](#功能建议)

---

## 行为准则

参与本项目即表示你同意遵守以下行为准则：

- 尊重他人，友善交流
- 接受建设性的批评和建议
- 关注对社区最有利的事情
- 对其他社区成员表示同理心

 unacceptable behavior 包括但不限于：骚扰、辱骂、歧视、人身攻击等。

---

## 如何贡献

你可以通过以下方式贡献：

1. **报告 Bug**：提交 Issue 描述遇到的问题
2. **功能建议**：提交 Issue 提出新功能或改进建议
3. **代码贡献**：提交 Pull Request 修复 Bug 或添加新功能
4. **文档改进**：完善 README、API 文档、部署指南等
5. **翻译贡献**：将文档翻译为其他语言
6. **社区支持**：回答其他用户的问题，帮助解决使用问题

---

## 开发环境搭建

### 前置要求

- Python ≥ 3.10
- MySQL ≥ 8.0
- Git

### 步骤

```bash
# 1. Fork 并克隆项目
git clone https://github.com/your-username/chatbi.git
cd chatbi

# 2. 创建虚拟环境
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# 3. 安装依赖
pip install -r requirements.txt
pip install -r requirements-dev.txt  # 开发依赖（如存在）

# 4. 配置环境变量
cp .env.example .env
# 编辑 .env，填入 MySQL 和 LLM 配置

# 5. 初始化数据库
mysql -u root -p < data/schema.sql
# （可选）生成模拟数据
python data/seed_data.py

# 6. 启动开发服务器
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

# 7. 运行测试
python -m pytest tests/
```

---

## 代码规范

### Python 代码

- 遵循 [PEP 8](https://peps.python.org/pep-0008/) 代码风格
- 使用 4 空格缩进，不使用 Tab
- 行长度不超过 120 字符
- 变量和函数使用 snake_case，类使用 PascalCase
- 所有公共函数和类必须有文档字符串（docstring）

```python
def generate_sql(question: str, metric_context: str = "") -> str:
    """
    根据自然语言问题生成 SQL 查询语句。

    Args:
        question: 用户的自然语言问题
        metric_context: RAG 检索到的指标口径信息（可选）

    Returns:
        生成的 SQL 语句字符串

    Raises:
        RuntimeError: LLM 调用失败时抛出
    """
    # 实现...
```

### 导入顺序

```python
# 1. 标准库
import os
import logging
from typing import Optional

# 2. 第三方库
from fastapi import FastAPI
from langgraph.graph import StateGraph

# 3. 本地模块
from app.config import config
from app.agent.state import ChatState
```

### 注释

- 代码应该自解释，注释用于解释"为什么"而不是"做什么"
- 复杂的算法或业务逻辑必须有注释说明
- TODO/FIXME 注释必须包含负责人和预计完成时间

---

## 提交规范

本项目使用 [Conventional Commits](https://www.conventionalcommits.org/) 规范。

### 提交格式

```
<type>(<scope>): <subject>

<body>

<footer>
```

### Type 类型

| 类型 | 说明 |
|------|------|
| `feat` | 新功能 |
| `fix` | Bug 修复 |
| `docs` | 文档变更 |
| `style` | 代码格式（不影响功能） |
| `refactor` | 重构（既不是新功能也不是修复） |
| `perf` | 性能优化 |
| `test` | 添加或修改测试 |
| `chore` | 构建过程或辅助工具的变动 |
| `ci` | CI/CD 配置变更 |

### 示例

```
feat(agent): 添加 SQL 自动纠错重试机制

- 实现 SQL 执行失败后的自动纠错流程
- 支持最多 2 次重试，可通过 MAX_SQL_RETRY 配置
- 添加错误信息反馈给 LLM 的 Prompt 优化

Closes #123
```

```
fix(database): 修复 SQL 安全校验误判字段名包含 DROP 的问题

- 修改关键字检测逻辑，使用 sqlparse 解析 token 而非简单字符串匹配
- 添加单元测试覆盖边界情况

Fixes #456
```

---

## Pull Request 流程

### 1. 创建分支

```bash
# 从 main 分支创建新分支
git checkout main
git pull origin main
git checkout -b feature/your-feature-name
# 或修复 Bug: git checkout -b fix/your-bug-fix
```

### 2. 开发和提交

```bash
# 编写代码
# 运行测试确保不破坏现有功能
python -m pytest tests/

# 提交代码
git add .
git commit -m "feat: 添加新功能"
```

### 3. 推送和创建 PR

```bash
git push origin feature/your-feature-name
```

然后在 GitHub 上创建 Pull Request。

### 4. PR 检查清单

提交 PR 前请确认：

- [ ] 代码遵循项目的代码规范
- [ ] 已添加或更新相关测试
- [ ] 所有测试通过
- [ ] 已更新相关文档（README、API 文档等）
- [ ] 提交信息符合 Conventional Commits 规范
- [ ] PR 标题清晰描述了变更内容
- [ ] PR 描述包含了变更的动机、实现方式和测试说明
- [ ] 关联了相关的 Issue（如适用）

### 5. 代码审查

- 维护者会在 3-5 个工作日内审查 PR
- 请积极回应审查意见，及时修改
- 如果 PR 长时间未得到回应，可以在评论中 @ 维护者

---

## 报告 Bug

请使用 GitHub Issue 报告 Bug，并提供以下信息：

1. **清晰的标题**：简要描述问题
2. **问题描述**：详细描述遇到的问题
3. **复现步骤**：如何复现这个问题
4. **期望行为**：你期望发生什么
5. **实际行为**：实际发生了什么
6. **环境信息**：操作系统、Python 版本、依赖版本
7. **相关日志/截图**：错误日志、控制台输出、截图等

**请不要在 Issue 中包含敏感信息**（如 API Key、密码、个人隐私数据等）。

---

## 功能建议

请使用 GitHub Issue 提出功能建议，并提供以下信息：

1. **问题描述**：这个功能是为了解决什么问题？
2. **期望的解决方案**：你期望的功能是什么样的？
3. **考虑过的替代方案**：你是否考虑过其他实现方式？
4. **补充信息**：任何其他相关信息、截图或参考链接

---

## 问题和帮助

如果你有任何问题或需要帮助：

1. 先查阅 [README.md](README.md) 和 [docs/](docs/) 目录下的文档
2. 搜索现有的 Issue，看是否有人遇到过类似问题
3. 如果没有找到答案，提交新的 Issue

---

## 致谢

感谢所有为这个项目做出贡献的人！

---

**再次感谢你的贡献！🎉**
