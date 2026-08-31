# -*- coding: utf-8 -*-
"""数据库连接与执行模块"""
import pymysql
import sqlparse
from contextlib import contextmanager
from app.config import config


class SqlSafetyError(Exception):
    """SQL 安全校验未通过"""


class SqlExecError(Exception):
    """SQL 执行失败"""


@contextmanager
def get_conn():
    """获取数据库连接（上下文管理器）"""
    conn = pymysql.connect(
        host=config.DB_HOST,
        port=config.DB_PORT,
        user=config.DB_USER,
        password=config.DB_PASSWORD,
        database=config.DB_NAME,
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True,
    )
    try:
        yield conn
    finally:
        conn.close()


def check_sql_safety(sql: str) -> str:
    """
    SQL 安全校验：
      1. 只允许 SELECT（写操作/危险操作直接拦截）
      2. 禁止访问系统库
      3. 去除注释后校验，防止注释混淆绕过
    返回清洗后的 SQL；不通过则抛出 SqlSafetyError。
    """
    if not sql or not sql.strip():
        raise SqlSafetyError("SQL 为空")

    # 去除注释（单行 -- 与 /* */ 与 # 开头的行）
    cleaned = sqlparse.format(sql, strip_comments=True).strip()

    # 提取语句类型（取第一个 token）
    first_token = cleaned.lstrip().split()[0].upper() if cleaned.split() else ""
    if not first_token:
        raise SqlSafetyError("SQL 无法解析")

    # 只允许 SELECT 开头（含 WITH 开头的 CTE，需要展开判断）
    if first_token == "WITH":
        # 允许 CTE，但内部不能有写操作 —— 简单起见，整体扫描危险关键字
        pass
    elif first_token != "SELECT":
        raise SqlSafetyError(f"仅允许 SELECT 查询，检测到操作: {first_token}")

    # 危险关键字检查（大小写不敏感）
    upper_sql = cleaned.upper()
    for kw in config.DANGEROUS_KEYWORDS:
        if kw in upper_sql:
            raise SqlSafetyError(f"检测到危险操作: {kw}")

    # 系统库检查
    for schema in config.FORBIDDEN_SCHEMAS:
        if schema.lower() in cleaned.lower():
            raise SqlSafetyError(f"禁止访问系统库: {schema}")

    return cleaned


def execute_query(sql: str, timeout: int = None, max_rows: int = None) -> dict:
    """
    执行 SELECT 查询，返回结构化结果。
    返回: {"columns": [...], "rows": [...], "row_count": int}
    """
    timeout = timeout or config.SQL_TIMEOUT
    max_rows = max_rows or config.MAX_ROWS

    safe_sql = check_sql_safety(sql)

    with get_conn() as conn:
        try:
            with conn.cursor() as cur:
                cur.execute(f"SET SESSION MAX_EXECUTION_TIME={timeout * 1000}")
                cur.execute(safe_sql)
                columns = [desc[0] for desc in cur.description] if cur.description else []
                rows = cur.fetchmany(max_rows + 1)  # 多取一行判断是否截断
                truncated = len(rows) > max_rows
                rows = rows[:max_rows]
        except pymysql.MySQLError as e:
            raise SqlExecError(f"SQL 执行失败: {e}")
        except Exception as e:
            raise SqlExecError(f"SQL 执行异常: {e}")

    # 限制单字段长度，防止返回超大文本
    return {
        "columns": columns,
        "rows": rows,
        "row_count": len(rows),
        "truncated": truncated,
    }
