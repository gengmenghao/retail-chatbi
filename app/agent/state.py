# -*- coding: utf-8 -*-
"""LangGraph Agent 状态定义"""
from typing import TypedDict, Annotated, Optional, List
import operator


class ChatState(TypedDict):
    # 输入
    question: str                       # 用户问题

    # 流程中间态
    metric_context: str                 # RAG 检索到的指标口径
    sql: str                            # 生成的 SQL
    sql_result: Optional[dict]          # 查询结果
    error: str                          # 错误信息
    retry_count: int                    # 已重试次数

    # 输出
    report: str                         # 分析报告
    answer: str                         # 最终回答（汇总）
    status: str                         # 最终状态: success / failed / blocked
    flow: Annotated[List[dict], operator.add]  # 流程记录（供前端展示）
