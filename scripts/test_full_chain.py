# -*- coding: utf-8 -*-
"""测试完整 ChatBI 链路：真实数据 + 真实业务问题"""
import sys
sys.path.insert(0, ".")

from app.rag.knowledge import reload as reload_kb, search_metrics
from app.agent.graph import run_agent

# 1. 重新加载 RAG 知识库
print("[1] 重新加载 RAG 指标口径知识库...")
reload_kb()
print("    知识库已更新\n")

# 2. 测试 RAG 检索
print("[2] RAG 检索测试:")
for q in ["净销售额怎么算", "优惠券核销率", "品类销售占比"]:
    ctx = search_metrics(q, top_k=1)
    hit = "命中" if ctx else "未命中"
    print(f"    '{q}' -> {hit}")
print()

# 3. 完整 Agent 链路测试
test_questions = [
    "8月净销售额是多少？",
    "各品类销售占比排名",
    "各大区的净销售额对比",
    "优惠券整体核销率是多少？",
    "会员等级分布情况",
]

print("[3] 完整 Agent 链路测试:")
print("=" * 60)
for i, q in enumerate(test_questions, 1):
    print(f"\n--- 问题 {i}: {q} ---")
    try:
        result = run_agent(q)
        print(f"  状态: {result.get('status')}")
        print(f"  SQL: {(result.get('sql') or '')[:150]}")
        sr = result.get('sql_result') or {}
        print(f"  返回: {sr.get('row_count', 0)} 行, 列={sr.get('columns', [])}")
        if sr.get('rows'):
            print(f"  首行: {sr['rows'][0]}")
        if result.get('report'):
            print(f"  报告: {(result.get('report') or '')[:120]}...")
        print(f"  流程: {' -> '.join(f['node'] for f in result.get('flow', []))}")
    except Exception as e:
        print(f"  失败: {e}")
        import traceback
        traceback.print_exc()

print("\n" + "=" * 60)
print("[完成] 全部测试结束")
