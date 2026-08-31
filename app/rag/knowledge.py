# -*- coding: utf-8 -*-
"""
RAG 指标口径知识库：将 docs/metrics.md 中的指标口径向量化，查询时检索相关口径。
用 chromadb 本地持久化存储。
"""
import re
import logging
import chromadb
from chromadb.utils import embedding_functions
from app.config import config

logger = logging.getLogger(__name__)

# 使用 OpenAI 兼容的 embedding？chromadb 内置 embedding 更省事。
# 这里用 chromadb 默认的 ONNX 内置 embedding（不需要外部 API，离线可用）。
_ef = embedding_functions.DefaultEmbeddingFunction()

_client = None
_collection = None


def _parse_metrics(md_text: str) -> list[dict]:
    """把 metrics.md 按指标切分成块，返回 [{id, text, meta}]"""
    blocks = []
    # 以 "## 指标 N：xxx" 为分隔
    parts = re.split(r"(?=## 指标 \d+)", md_text)
    for idx, part in enumerate(parts):
        part = part.strip()
        if not part or not part.startswith("## 指标"):
            continue
        # 提取指标名（标题行）
        m = re.match(r"## 指标 \d+：(.+)", part)
        name = m.group(1).strip() if m else f"指标{idx}"
        blocks.append({
            "id": f"metric_{idx}",
            "text": part,
            "meta": {"name": name},
        })
    return blocks


def _ensure_collection():
    global _client, _collection
    if _collection is not None:
        return _collection
    _client = chromadb.PersistentClient(path=config.CHROMA_DIR)
    _collection = _client.get_or_create_collection(
        name="metrics_kb",
        embedding_function=_ef,
        metadata={"hnsw:space": "cosine"},
    )
    # 若知识库为空，则加载指标文档
    if _collection.count() == 0:
        _load_metrics(_collection)
    return _collection


def _load_metrics(collection):
    import os
    if not os.path.exists(config.METRICS_DOC):
        logger.warning(f"指标文档不存在: {config.METRICS_DOC}")
        return
    with open(config.METRICS_DOC, "r", encoding="utf-8") as f:
        md = f.read()
    blocks = _parse_metrics(md)
    if not blocks:
        return
    collection.add(
        ids=[b["id"] for b in blocks],
        documents=[b["text"] for b in blocks],
        metadatas=[b["meta"] for b in blocks],
    )
    logger.info(f"已加载 {len(blocks)} 条指标口径到知识库")


def reload():
    """重新加载知识库（指标文档更新后调用）"""
    global _client, _collection
    if _collection is not None:
        _client.delete_collection("metrics_kb")
        _collection = None
    _ensure_collection()


def search_metrics(query: str, top_k: int = 2) -> str:
    """
    检索与 query 相关的指标口径，返回拼接后的口径文本（供 LLM 使用）。
    检索不到时返回空字符串。
    """
    collection = _ensure_collection()
    try:
        res = collection.query(query_texts=[query], n_results=top_k)
        docs = res["documents"][0] if res["documents"] else []
        if not docs:
            return ""
        return "\n\n".join(docs)
    except Exception as e:
        logger.warning(f"RAG 检索失败: {e}")
        return ""
