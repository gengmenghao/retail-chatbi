# -*- coding: utf-8 -*-
"""全局配置：从环境变量 / .env 读取"""
import os
from pathlib import Path
from dotenv import load_dotenv

# 项目根目录
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class Config:
    # ---- MySQL ----
    DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
    DB_PORT = int(os.getenv("DB_PORT", "3306"))
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "123456")
    DB_NAME = os.getenv("DB_NAME", "chatbi")

    # ---- LLM (OpenAI 兼容) ----
    LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.deepseek.com")
    LLM_API_KEY = os.getenv("LLM_API_KEY", "")
    LLM_MODEL = os.getenv("LLM_MODEL", "deepseek-chat")
    # 可选：区分"生成SQL"和"生成报告"的模型（复杂问题用更强模型）
    LLM_MODEL_REPORT = os.getenv("LLM_MODEL_REPORT", "")

    # ---- Agent 参数 ----
    MAX_SQL_RETRY = int(os.getenv("MAX_SQL_RETRY", "2"))      # SQL 生成失败重试次数
    MAX_LLM_RETRY = int(os.getenv("MAX_LLM_RETRY", "3"))      # LLM 调用失败重试次数
    SQL_TIMEOUT = int(os.getenv("SQL_TIMEOUT", "10"))          # SQL 执行超时（秒）
    MAX_ROWS = int(os.getenv("MAX_ROWS", "1000"))              # 单次返回最大行数

    # ---- 安全 ----
    # 危险/写操作 SQL 关键字黑名单
    DANGEROUS_KEYWORDS = [
        "DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "TRUNCATE", "CREATE",
        "GRANT", "REVOKE", "RENAME", "REPLACE", "LOAD", "OUTFILE", "INTO OUTFILE",
    ]
    # 禁止访问的系统库
    FORBIDDEN_SCHEMAS = ["information_schema", "mysql", "performance_schema", "sys"]

    # ---- RAG ----
    CHROMA_DIR = os.getenv("CHROMA_DIR", str(BASE_DIR / "data" / "chroma_db"))
    METRICS_DOC = os.getenv("METRICS_DOC", str(BASE_DIR / "docs" / "metrics.md"))

    # ---- 表结构说明文件（喂给 LLM） ----
    TABLE_SCHEMA_DOC = os.getenv("TABLE_SCHEMA_DOC", str(BASE_DIR / "data" / "table_schema.md"))

    # ---- 访问认证（HTTP Basic Auth）----
    AUTH_ENABLED = os.getenv("AUTH_ENABLED", "true").lower() == "true"
    AUTH_USER = os.getenv("AUTH_USER", "admin")
    AUTH_PASSWORD = os.getenv("AUTH_PASSWORD", "chatbi2026")


config = Config()
