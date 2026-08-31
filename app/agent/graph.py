# -*- coding: utf-8 -*-
"""LangGraph Agent 图组装：思考-执行-重试闭环"""
import logging
from langgraph.graph import StateGraph, START, END
from app.agent.state import ChatState
from app.agent import nodes
from app.config import config

logger = logging.getLogger(__name__)


# ---------- 条件路由函数 ----------

def route_after_intent(state: ChatState) -> str:
    """意图解析后：拦截则结束，否则继续"""
    if state.get("status") in ("failed", "blocked"):
        return "end"
    return "continue"


def route_after_generate_sql(state: ChatState) -> str:
    """生成 SQL 后：失败则结束，否则执行"""
    if state.get("status") == "failed":
        return "end"
    return "continue"


def route_after_check(state: ChatState) -> str:
    """
    结果检查后的路由：
      - 有错误且未到重试上限（check_result 已自增） -> retry
      - 终止态（failed / success_empty / 已给出最终回答） -> end
      - 正常 -> report
    """
    if state.get("error") and state.get("status") != "failed":
        return "retry"
    if state.get("status") in ("failed", "success_empty"):
        return "end"
    if state.get("answer") and not state.get("report"):
        return "end"
    return "report"


def build_graph():
    builder = StateGraph(ChatState)

    builder.add_node("intent_parse", nodes.intent_parse)
    builder.add_node("retrieve_metric", nodes.retrieve_metric)
    builder.add_node("generate_sql", nodes.generate_sql_node)
    builder.add_node("execute_sql", nodes.execute_sql_node)
    builder.add_node("check_result", nodes.check_result)
    builder.add_node("regenerate_sql", nodes.regenerate_sql_node)
    builder.add_node("generate_report", nodes.generate_report)

    builder.add_edge(START, "intent_parse")
    builder.add_conditional_edges(
        "intent_parse",
        route_after_intent,
        {"continue": "retrieve_metric", "end": END},
    )
    builder.add_edge("retrieve_metric", "generate_sql")
    builder.add_conditional_edges(
        "generate_sql",
        route_after_generate_sql,
        {"continue": "execute_sql", "end": END},
    )
    builder.add_edge("execute_sql", "check_result")
    builder.add_conditional_edges(
        "check_result",
        route_after_check,
        {
            "retry": "regenerate_sql",
            "report": "generate_report",
            "end": END,
        },
    )
    builder.add_edge("regenerate_sql", "execute_sql")
    builder.add_edge("generate_report", END)

    return builder.compile()


# 全局编译好的图
_agent = None


def get_agent():
    global _agent
    if _agent is None:
        _agent = build_graph()
    return _agent


def run_agent(question: str) -> dict:
    """执行一次 Agent 对话，返回结构化结果"""
    graph = get_agent()
    initial = {
        "question": question,
        "metric_context": "",
        "sql": "",
        "sql_result": None,
        "error": "",
        "retry_count": 0,
        "report": "",
        "answer": "",
        "status": "",
        "flow": [],
    }
    final = graph.invoke(initial)
    return final
