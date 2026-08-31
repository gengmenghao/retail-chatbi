# -*- coding: utf-8 -*-
"""LLM 客户端：OpenAI 兼容接口，支持 DeepSeek / 豆包(火山方舟) 等"""
import time
import logging
from openai import OpenAI
from app.config import config

logger = logging.getLogger(__name__)


class LLMClient:
    def __init__(self, base_url: str = None, api_key: str = None, model: str = None):
        self.base_url = base_url or config.LLM_BASE_URL
        self.api_key = api_key or config.LLM_API_KEY
        self.model = model or config.LLM_MODEL
        self.client = OpenAI(base_url=self.base_url, api_key=self.api_key)

    def chat(self, messages, temperature: float = 0.2, max_tokens: int = 2048) -> str:
        """
        调用 LLM。带指数退避重试，最大重试 MAX_LLM_RETRY 次。
        messages: [{"role": "system", "content": ...}, {"role": "user", "content": ...}]
        """
        last_err = None
        for attempt in range(config.MAX_LLM_RETRY):
            try:
                resp = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
                return resp.choices[0].message.content.strip()
            except Exception as e:
                last_err = e
                wait = 2 ** attempt
                logger.warning(f"LLM 调用失败(第{attempt+1}次): {e}, {wait}s 后重试")
                time.sleep(wait)
        raise RuntimeError(f"LLM 调用多次失败: {last_err}")


# 全局单例
_llm = None


def get_llm() -> LLMClient:
    global _llm
    if _llm is None:
        _llm = LLMClient()
    return _llm
