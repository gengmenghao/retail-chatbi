# -*- coding: utf-8 -*-
"""NL2SQL：自然语言转 SQL"""
import re
import logging
from app.llm.client import get_llm
from app.config import config

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """你是一名资深的数据分析师，负责将用户的自然语言问题转换为 MySQL SQL 查询语句。

## 数据库表结构
请严格依据以下表结构说明生成 SQL：
{table_schema}

## 生成 SQL 的硬性规则
1. 只返回 SQL 语句本身，不要任何解释、前后缀、markdown 代码块标记
2. 只允许 SELECT 查询
3. 必须包含必要的时间范围过滤；用户未指定时默认最近一年（2025-08-31 至 2026-08-31）
4. 聚合查询用 GROUP BY + ORDER BY
5. 返回字段用中文别名
6. 需要明确分子分母的率指标，先算分子再算分母
7. 涉及金额单位是元
8. 多表关联用别名
9. **LIMIT 使用规则（非常重要）**：
   - 统计/聚合类查询（含 COUNT、SUM、AVG、GROUP BY）**绝对不要加 LIMIT**，必须返回全部统计结果
   - 排名类查询（如"前10""TOP N"）按用户要求的数量加 LIMIT N
   - 只有原始明细查询（返回一条条具体记录，如"查询贵宾券使用明细"）才加 LIMIT 50
   - 用户问"有多少""数量""占比""对比""分布"等统计类问题时，**禁止加 LIMIT**
"""

# 允许从 LLM 输出中提取 SQL 的几种模式
SQL_PATTERNS = [
    re.compile(r"```sql\s*(.*?)\s*```", re.S | re.I),
    re.compile(r"```\s*(.*?)\s*```", re.S),
    re.compile(r"(SELECT\s+.*?;)", re.S | re.I),
    re.compile(r"(SELECT\s+.*)", re.S | re.I),
]


def extract_sql(text: str) -> str:
    """从 LLM 输出中提取纯 SQL（容忍各种包装）"""
    if not text:
        return ""
    # 优先匹配代码块
    for pat in SQL_PATTERNS[:2]:
        m = pat.search(text)
        if m:
            return m.group(1).strip().rstrip(";")
    # 尝试直接找 SELECT 开始
    idx = text.upper().find("SELECT")
    if idx >= 0:
        return text[idx:].strip().rstrip(";")
    return text.strip().rstrip(";")


def generate_sql(question: str, metric_context: str = "") -> str:
    """
    根据自然语言问题生成 SQL。
    metric_context: RAG 检索到的指标口径信息（可选），用于提升准确性。
    """
    with open(config.TABLE_SCHEMA_DOC, "r", encoding="utf-8") as f:
        table_schema = f.read()

    system = SYSTEM_PROMPT.format(table_schema=table_schema)

    user_prompt = f"用户问题：{question}\n"
    if metric_context:
        user_prompt += (
            f"\n## 相关指标口径（必须遵守）\n{metric_context}\n"
        )
    user_prompt += "\n请生成 SQL："

    llm = get_llm()
    raw = llm.chat([
        {"role": "system", "content": system},
        {"role": "user", "content": user_prompt},
    ])
    return extract_sql(raw)


def regenerate_sql(question: str, error_info: str, metric_context: str = "") -> str:
    """
    修正 SQL：把执行错误信息反馈给 LLM，重新生成。
    """
    with open(config.TABLE_SCHEMA_DOC, "r", encoding="utf-8") as f:
        table_schema = f.read()

    system = SYSTEM_PROMPT.format(table_schema=table_schema)

    user_prompt = (
        f"用户问题：{question}\n"
        f"上一次生成的 SQL 执行失败，错误信息如下：\n{error_info}\n\n"
        f"请分析错误原因，重新生成正确的 SQL。只返回 SQL：\n"
    )
    if metric_context:
        user_prompt = user_prompt.replace("请分析错误原因", f"参考口径：\n{metric_context}\n\n请分析错误原因")

    llm = get_llm()
    raw = llm.chat([
        {"role": "system", "content": system},
        {"role": "user", "content": user_prompt},
    ])
    return extract_sql(raw)
