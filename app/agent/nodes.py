# -*- coding: utf-8 -*-
"""LangGraph Agent 各节点实现"""
import logging
from app.agent.state import ChatState
from app.rag.knowledge import search_metrics
from app.services.nl2sql import generate_sql, regenerate_sql
from app.database import execute_query, SqlSafetyError, SqlExecError
from app.config import config
from app.llm.client import get_llm

logger = logging.getLogger(__name__)


def _log_flow(state: ChatState, node: str, message: str, data: dict = None):
    """向流程记录追加一条"""
    return {
        "flow": [{
            "node": node,
            "message": message,
            "data": data,
        }]
    }


def intent_parse(state: ChatState) -> dict:
    """
    节点1：意图解析。判断问题是否属于可回答的业务取数/分析范围。
    规则化判断 + LLM 兜底（轻量，非必调）。
    """
    question = state.get("question", "").strip()
    if not question:
        return {
            "status": "failed",
            "answer": "请提供你要查询的问题。",
            **_log_flow(state, "intent_parse", "问题为空"),
        }

    # 规则化拦截：明显与业务数据无关的问题（无 LLM 调用，省成本）
    irrelevant_markers = ["天气", "股票", "新闻", "python怎么写", "帮我写代码", "吃了吗"]
    for marker in irrelevant_markers:
        if marker in question:
            return {
                "status": "blocked",
                "answer": "我专注于零售会员业务数据的查询与分析，请提出与销售、会员、商品、优惠券等相关的业务问题。",
                **_log_flow(state, "intent_parse", f"识别为无关问题（命中：{marker}）"),
            }

    return {
        **_log_flow(state, "intent_parse", "意图解析通过：业务取数/分析问题"),
    }


def retrieve_metric(state: ChatState) -> dict:
    """节点2：RAG 检索指标口径"""
    question = state.get("question", "")
    ctx = search_metrics(question, top_k=2)
    if ctx:
        return {
            "metric_context": ctx,
            **_log_flow(state, "retrieve_metric", "已检索到相关指标口径", {"len": len(ctx)}),
        }
    return {
        "metric_context": "",
        **_log_flow(state, "retrieve_metric", "未检索到匹配口径（将依赖通用规则生成 SQL）"),
    }


def generate_sql_node(state: ChatState) -> dict:
    """节点3：生成 SQL"""
    question = state.get("question", "")
    metric_ctx = state.get("metric_context", "")
    try:
        sql = generate_sql(question, metric_context=metric_ctx)
        return {
            "sql": sql,
            **_log_flow(state, "generate_sql", "已生成 SQL", {"sql": sql}),
        }
    except Exception as e:
        logger.error(f"生成 SQL 失败: {e}")
        return {
            "error": f"SQL 生成失败: {e}",
            "status": "failed",
            "answer": f"生成 SQL 时出错：{e}",
            **_log_flow(state, "generate_sql", f"生成失败：{e}"),
        }


def execute_sql_node(state: ChatState) -> dict:
    """节点4：执行 SQL"""
    sql = state.get("sql", "")
    if not sql:
        return {
            "error": "SQL 为空",
            "status": "failed",
            "answer": "未能生成有效的查询语句。",
            **_log_flow(state, "execute_sql", "SQL 为空"),
        }
    try:
        result = execute_query(sql)
        return {
            "sql_result": result,
            **_log_flow(state, "execute_sql", f"查询成功，返回 {result['row_count']} 行", {
                "row_count": result["row_count"], "columns": result["columns"],
            }),
        }
    except SqlSafetyError as e:
        return {
            "error": str(e),
            "status": "failed",
            "answer": f"查询被安全校验拦截：{e}",
            **_log_flow(state, "execute_sql", f"安全拦截：{e}"),
        }
    except SqlExecError as e:
        # 交给 check_result 走重试逻辑
        return {
            "error": str(e),
            **_log_flow(state, "execute_sql", f"执行失败：{e}"),
        }
    except Exception as e:
        return {
            "error": str(e),
            "status": "failed",
            "answer": f"查询异常：{e}",
            **_log_flow(state, "execute_sql", f"异常：{e}"),
        }


def check_result(state: ChatState) -> dict:
    """
    节点5：结果检查，决定走重试还是继续。
    返回 dict 中不带 route 时由条件边决定（route 通过函数读取 state）。
    """
    error = state.get("error", "")
    retry_count = state.get("retry_count", 0)
    sql_result = state.get("sql_result")

    if error and retry_count < config.MAX_SQL_RETRY:
        return {
            "retry_count": retry_count + 1,
            **_log_flow(state, "check_result", f"执行失败，准备第 {retry_count+1} 次重试", {"error": error}),
        }
    if error:
        return {
            "status": "failed",
            "answer": f"多次尝试后仍无法完成查询：{error}",
            **_log_flow(state, "check_result", f"重试耗尽，失败：{error}"),
        }
    if sql_result and sql_result.get("row_count", 0) == 0:
        return {
            "answer": "查询执行成功，但未查询到相关数据。请尝试换个问法或调整时间范围。",
            "status": "success_empty",
            **_log_flow(state, "check_result", "查询成功但无数据"),
        }
    return {
        **_log_flow(state, "check_result", "查询成功，继续生成分析报告"),
    }


def regenerate_sql_node(state: ChatState) -> dict:
    """节点6：修正 SQL（重试）"""
    question = state.get("question", "")
    error = state.get("error", "")
    metric_ctx = state.get("metric_context", "")
    try:
        sql = regenerate_sql(question, error, metric_context=metric_ctx)
        return {
            "sql": sql,
            "error": "",
            **_log_flow(state, "regenerate_sql", "已重新生成 SQL", {"sql": sql}),
        }
    except Exception as e:
        return {
            "error": f"SQL 修正失败: {e}",
            "status": "failed",
            "answer": f"SQL 修正失败：{e}",
            **_log_flow(state, "regenerate_sql", f"修正失败：{e}"),
        }


def generate_report(state: ChatState) -> dict:
    """节点7：基于查询结果生成分析报告"""
    question = state.get("question", "")
    sql = state.get("sql", "")
    result = state.get("sql_result") or {}

    columns = result.get("columns", [])
    rows = result.get("rows", [])
    row_count = result.get("row_count", 0)

    # 把查询结果压缩成文本喂给 LLM
    data_text = _format_result_for_llm(columns, rows, row_count)

    # 判断 SQL 是否含 LIMIT（明细截断）
    has_limit = "LIMIT" in sql.upper()
    limit_note = ""
    if has_limit:
        limit_note = (
            "\n\n⚠️ 注意：执行的 SQL 中包含 LIMIT，说明这是被截断的明细数据，"
            "返回行数不等于数据总量。报告中不要把返回行数当作统计总数，"
            "如需总数请从聚合结果字段中读取，或明确说明这是部分明细。"
        )

    prompt = (
        f"用户问题：{question}\n"
        f"执行的 SQL：{sql}\n"
        f"查询结果：\n{data_text}"
        f"{limit_note}\n\n"
        f"请基于以上数据输出一份简洁的业务分析报告，包含三部分：\n"
        f"1. **数据概览**：用一两句话概括核心数据。\n"
        f"2. **关键发现**：识别数据中的趋势、异常或亮点，尽量给出业务解释（2-3 点）。\n"
        f"3. **业务建议**：基于数据给出可落地的运营建议（2-3 条）。\n"
        f"要求：语言精炼、有业务洞察、避免空话套话，用 markdown 输出。"
    )
    try:
        report = get_llm().chat(
            [{"role": "system", "content": "你是一名资深零售行业数据分析师，擅长从数据中发现业务洞察并给出建议。"},
             {"role": "user", "content": prompt}],
            temperature=0.3,
        )
        return {
            "report": report,
            "status": "success",
            **_log_flow(state, "generate_report", "分析报告生成完成"),
        }
    except Exception as e:
        # 报告生成失败不致命，退回原始数据
        return {
            "report": f"> ⚠️ 分析报告生成失败（{e}），以下为原始查询结果：\n\n{data_text}",
            "status": "success",
            **_log_flow(state, "generate_report", f"报告生成失败，回退原始数据：{e}"),
        }


def _format_result_for_llm(columns, rows, row_count) -> str:
    """把查询结果格式化为紧凑文本"""
    if not columns:
        return "（无结果）"
    header = " | ".join(str(c) for c in columns)
    lines = [header, "---"]
    for r in rows[:50]:  # 最多展示50行给LLM
        lines.append(" | ".join(str(r.get(c, "")) for c in columns))
    lines.append(f"（共 {row_count} 行）")
    return "\n".join(lines)
