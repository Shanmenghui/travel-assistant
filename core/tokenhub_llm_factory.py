# core/tokenhub_llm_factory.py —— LLM 单例工厂
# 封装 ChatOpenAI 实例创建、重试策略、异常分类
# 对外提供 invoke_with_retry / stream_with_retry 两个核心方法

import logging
import time
import uuid
from typing import List, Generator, Optional

from langchain_openai import ChatOpenAI
from langchain_core.messages import BaseMessage
from langchain_core.outputs import LLMResult
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type, before_sleep_log

from config.settings import settings
from core.exceptions import LLMNetworkError, LLMAuthError, LLMQuotaError, LLMParamError, LLMServerError

logger = logging.getLogger(__name__)


class TokenHubLLMFactory:
    """ChatOpenAI 单例工厂 + 带重试的调用方法"""

    _instance: Optional[ChatOpenAI] = None

    # ======================== 单例获取 ========================

    @classmethod
    def get_llm_instance(cls) -> ChatOpenAI:
        """获取全局唯一的 ChatOpenAI 实例（线程安全由 GIL 保证）"""
        if cls._instance is None:
            cls._instance = ChatOpenAI(
                model=settings.model_name,
                api_key=settings.api_key.get_secret_value(),
                base_url=settings.base_url,
                temperature=settings.temperature,
                max_tokens=settings.max_tokens,
                timeout=settings.timeout,
                max_retries=0,  # 关闭内置重试，使用 tenacity 手动控制
            )
            logger.info(
                f"LLM 实例已创建 | model={settings.model_name} | base_url={settings.base_url}"
            )
        return cls._instance

    @classmethod
    def get_llm_with_tools(cls, tools: list) -> ChatOpenAI:
        """获取绑定了工具（function calling）的 LLM 实例"""
        llm = cls.get_llm_instance()
        return llm.bind_tools(tools)

    # ======================== 同步调用 (invoke) ========================

    @classmethod
    @retry(
        stop=stop_after_attempt(settings.retry_times),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((LLMNetworkError, LLMServerError)),
        before_sleep=before_sleep_log(logger, logging.WARNING),
        reraise=True,
    )
    def invoke_with_retry(cls, messages: List[BaseMessage]) -> LLMResult:
        """同步调用 LLM，自动重试网络/服务端异常"""
        request_id = str(uuid.uuid4())[:8]
        start_time = time.time()
        llm = cls.get_llm_instance()

        try:
            logger.info(
                f"[{request_id}] [{settings.model_name}] invoke_start | msg_count={len(messages)} | timeout={settings.timeout}s"
            )
            result = llm.invoke(messages)
            elapsed = int((time.time() - start_time) * 1000)
            logger.info(
                f"[{request_id}] [{settings.model_name}] invoke_success | elapsed={elapsed}ms"
            )
            return result
        except Exception as e:
            elapsed = int((time.time() - start_time) * 1000)
            cls._classify_and_raise(e, request_id, elapsed)

    # ======================== 流式调用 (stream) ========================

    @classmethod
    @retry(
        stop=stop_after_attempt(settings.retry_times),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((LLMNetworkError, LLMServerError)),
        before_sleep=before_sleep_log(logger, logging.WARNING),
        reraise=True,
    )
    def stream_with_retry(cls, messages: List[BaseMessage]) -> Generator:
        """流式调用 LLM，逐 chunk yield，自动重试网络/服务端异常"""
        request_id = str(uuid.uuid4())[:8]
        start_time = time.time()
        llm = cls.get_llm_instance()

        try:
            logger.info(
                f"[{request_id}] [{settings.model_name}] stream_start | msg_count={len(messages)} | timeout={settings.timeout}s"
            )
            for chunk in llm.stream(messages):
                yield chunk
            elapsed = int((time.time() - start_time) * 1000)
            logger.info(
                f"[{request_id}] [{settings.model_name}] stream_success | elapsed={elapsed}ms"
            )
        except Exception as e:
            elapsed = int((time.time() - start_time) * 1000)
            cls._classify_and_raise(e, request_id, elapsed)

    # ======================== 异常分类 ========================

    @staticmethod
    def _classify_and_raise(e: Exception, request_id: str, elapsed: int):
        """根据异常信息关键词，映射到自定义异常类"""
        error_msg = str(e).lower()
        logger.error(
            f"[{request_id}] [{settings.model_name}] request_failed | error={error_msg} | elapsed={elapsed}ms"
        )

        if any(kw in error_msg for kw in ["timeout", "connection", "network", "timed out"]):
            raise LLMNetworkError(str(e)) from e
        elif any(kw in error_msg for kw in ["auth", "invalid", "api key", "permission", "unauthorized", "401", "403"]):
            raise LLMAuthError(str(e)) from e
        elif any(kw in error_msg for kw in ["quota", "rate limit", "429", "insufficient"]):
            raise LLMQuotaError(str(e)) from e
        elif any(kw in error_msg for kw in ["500", "502", "503", "server error", "internal error"]):
            raise LLMServerError(str(e)) from e
        else:
            raise LLMParamError(str(e)) from e
