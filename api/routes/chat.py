# api/routes/chat.py —— 聊天路由
# 提供 /api/chat/sync 同步对话 和 /api/chat/stream 流式对话（SSE）

import json
from typing import List, Dict, Optional

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from service.llm_chat_service import LLMService
from tools.weather_tool import get_weather

router = APIRouter(prefix="/api/chat", tags=["chat"])

# 额外创建天气路由
weather_router = APIRouter(prefix="/api/weather", tags=["weather"])


# ======================== 请求模型 ========================

class ChatRequest(BaseModel):
    """聊天请求体"""
    messages: List[Dict[str, str]] = Field(
        ...,
        description="对话消息列表，每项包含 role(user/assistant/system) 和 content",
        examples=[[
            {"role": "user", "content": "你好，请帮我规划广州三日游"}
        ]]
    )
    system_prompt: Optional[str] = Field(
        None,
        description="可选的自定义系统提示词，不传则使用默认旅游助手提示词"
    )


# ======================== 同步对话 ========================

import logging
logger = logging.getLogger('api.routes.chat')

@router.post(
    "/sync",
    summary="同步对话",
    description="发送完整对话历史，一次性返回 AI 回复（含 token 用量）"
)
async def chat_sync(request: ChatRequest):
    """同步对话接口 — 等待模型完整回复后一次性返回"""
    logger.info(f"收到同步对话请求: messages={request.messages}")
    logger.info(f"系统提示词: {request.system_prompt}")
    
    result = LLMService.chat_sync(
        messages=request.messages,
        system_prompt=request.system_prompt
    )
    
    logger.info(f"对话结果: success={result.get('success')}")
    if result.get('success'):
        content = result['data']['content']
        logger.info(f"回复内容长度: {len(content)}")
        logger.info(f"回复内容预览: {content[:100]}")

    if not result["success"]:
        raise HTTPException(status_code=400, detail=result)

    return result


# ======================== 流式对话（SSE） ========================

@router.post(
    "/stream",
    summary="流式对话 (SSE)",
    description="发送对话历史，通过 Server-Sent Events 逐 chunk 流式返回 AI 回复"
)
async def chat_stream(request: ChatRequest):
    """流式对话接口 — 手动格式化 SSE，避免 sse_starlette 兼容性问题"""

    async def event_generator():
        for sse_event in LLMService.chat_stream(
            messages=request.messages,
            system_prompt=request.system_prompt
        ):
            # sse_event 是 ServerSentEvent 对象，手动编码为字节流
            yield sse_event.encode()

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        }
    )


# ======================== 天气查询 ========================


@weather_router.get("", summary="查询城市天气")
async def weather_query(city: str = "北京"):
    """直接查询指定城市的天气（免费 Open-Meteo API）

    - **city**: 城市名称，如"北京"、"上海"、"东京"、"London"
    """
    result = get_weather(city)
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result)
    return result
