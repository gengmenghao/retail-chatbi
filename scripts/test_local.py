# -*- coding: utf-8 -*-
"""本地测试：不依赖 LLM 的部分"""
import sys
sys.path.insert(0, ".")

# 1. 模块导入测试
from app.config import config
from app.database import check_sql_safety, execute_query, SqlSafetyError, SqlExecError
from app.rag.knowledge import search_metrics, _ensure_collection
print("[1] 模块导入 OK")
print("    DB:", config.DB_HOST, config.DB_NAME, "| LLM:", config.LLM_BASE_URL, config.LLM_MODEL)

# 2. SQL 安全校验测试
tests = [
    ("SELECT * FROM members", True),
    ("SELECT COUNT(*) FROM orders WHERE order_date > '2026-01-01'", True),
    ("DROP TABLE members", False),
    ("DELETE FROM members", False),
    ("SELECT * FROM information_schema.tables", False),
    ("UPDATE orders SET order_amount=0", False),
    ("SELECT * FROM members -- comment", True),
]
print("[2] SQL 安全校验:")
all_pass = True
for sql, should_pass in tests:
    try:
        check_sql_safety(sql)
        ok = True
    except SqlSafetyError:
        ok = False
    result = "PASS" if ok == should_pass else "FAIL"
    if ok != should_pass:
        all_pass = False
    print(f"    [{result}] {sql[:55]}")
print(f"    -> 安全校验 {'全部通过' if all_pass else '存在失败'}")

# 3. SQL 执行测试
print("[3] SQL 执行测试:")
try:
    res = execute_query("SELECT member_level, COUNT(*) AS 会员数 FROM members GROUP BY member_level ORDER BY member_level")
    print(f"    查询成功: {res['row_count']} 行, 列={res['columns']}")
    for r in res["rows"][:5]:
        print(f"      {r}")
except SqlExecError as e:
    print(f"    查询失败: {e}")

# 4. RAG 知识库加载与检索
print("[4] RAG 指标口径检索:")
try:
    _ensure_collection()
    ctx = search_metrics("会员复购率怎么算", top_k=1)
    print(f"    检索'复购率' -> {'命中' if ctx else '未命中'}")
    if ctx:
        print(f"      {ctx[:120]}...")
    ctx2 = search_metrics("生日券核销率", top_k=1)
    print(f"    检索'生日券核销率' -> {'命中' if ctx2 else '未命中'}")
except Exception as e:
    print(f"    RAG 初始化失败: {e}")

print("\n[完成] 本地无 LLM 部分测试结束")
