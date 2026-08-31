# -*- coding: utf-8 -*-
"""读取用户上传的Excel文件结构"""
import sys
import pandas as pd

files = [
    r"D:\电脑管家迁移文件\xwechat_files\wxid_hykqnubhs79h12_fcea\temp\RWTemp\2026-08\e3654a2e2c62d5c2ab5bcfe4aca6b5f2\会员券明细表.xlsx",
    r"D:\电脑管家迁移文件\xwechat_files\wxid_hykqnubhs79h12_fcea\temp\RWTemp\2026-08\e3654a2e2c62d5c2ab5bcfe4aca6b5f2\8月消费明细).xlsx",
]

for f in files:
    print("=" * 70)
    print(f"文件: {f.split(chr(92))[-1]}")
    print("=" * 70)
    try:
        xl = pd.ExcelFile(f)
        print(f"Sheet列表: {xl.sheet_names}")
        for sheet in xl.sheet_names:
            df = pd.read_excel(f, sheet_name=sheet, nrows=5)
            print(f"\n--- Sheet: {sheet} ---")
            print(f"列名 ({len(df.columns)}列): {list(df.columns)}")
            print(f"前3行数据:")
            print(df.head(3).to_string())
            # 读全部行数
            df_full = pd.read_excel(f, sheet_name=sheet)
            print(f"总行数: {len(df_full)}")
    except Exception as e:
        print(f"读取失败: {e}")
    print()
