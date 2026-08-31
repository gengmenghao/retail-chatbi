# -*- coding: utf-8 -*-
"""测试 LLM 连通性 + NL2SQL + 完整 Agent 链路"""
import sys
sys.path.insert(0, ".")

from app.llm.client import get_llm
from app.services.nl2sql import generate_sql
from app.agent.graph import run_agent

print("=" * 60)
print("[1] LLM 连通性测试")
print("=" * 60)
try:
    llm = get_llm()
    resp = llm.chat([{"role": "user", "content": "用一句话回答：零售会员数据分析的核心指标有哪些？"}], max_tokens=100)
    print(f"LLM 响应: {resp[:120]}")
    print("[1] PASS\n")
except Exception as e:
    print(f"[1] FAIL: {e}")
    sys.exit(1)

print("=" * 60)
print("[2] NL2SQL 生成测试（3个问题）")
print("=" * 60)
questions = [
    "近30天新增会员数是多少？",
    "各会员等级的复购率对比",
    "上个月各品类销售占比",
]
for q in questions:
    try:
        sql = generate_sql(q)
        print(f"\nQ: {q}")
        print(f"SQL: {sql[:200]}")
    except Exception as e:
        print(f"\nQ: {q}")
        print(f"FAIL: {e}")

print("\n" + "=" * 60)
print("[3] 完整 Agent 链路测试（1个问题）")
print("=" * 60)
try:
    result = run_agent("近30天新增会员数是多少？")
    print(f"状态: {result.get('status')}")
    print(f"SQL: {result.get('sql', '')[:200]}")
    sr = result.get('sql_result') or {}
    print(f"返回行数: {sr.get('row_count', 0)}")
    print(f"列: {sr.get('columns', [])}")
    if sr.get('rows'):
        print(f"首行: {sr['rows'][0]}")
    print(f"报告: {(result.get('report') or '')[:200]}")
    print(f"流程: {' -> '.join(f['node'] for f in result.get('flow', []))}")
    print("[3] PASS")
except Exception as e:
    print(f"[3] FAIL: {e}")
    import traceback
    traceback.print_exc()
