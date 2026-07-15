import json
import logging
from typing import List, Dict, Any, Generator, Optional

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage, AIMessage, ToolMessage
from langchain_core.tools import tool
from sse_starlette.event import ServerSentEvent

from config.settings import settings
from core.tokenhub_llm_factory import TokenHubLLMFactory
from core.exceptions import (
    LLMNetworkError, LLMAuthError, LLMQuotaError, LLMParamError, LLMServerError
)
from tools.weather_tool import get_weather, analyze_weather_intent, format_weather_response, extract_city
from tools.baidu_map_tool import search_poi, format_poi_response, analyze_poi_intent

logger = logging.getLogger(__name__)


@tool
def query_weather(city: str) -> str:
    """查询城市天气。

    Args:
        city: 城市名称，如"北京"、"上海"、"广州"、"东京"等。

    Returns:
        格式化的天气信息字符串，包含当前天气、温度、湿度、风速、紫外线指数和未来5天预报。
    """
    result = get_weather(city, settings.qweather_api_key)
    return format_weather_response(result)


@tool
def search_places(query: str, city: str) -> str:
    """搜索城市中的地点。

    Args:
        query: 搜索关键词，如"宠物友好餐厅"、"适合自驾的旅游景点"、"亲子乐园"等。
        city: 城市名称，如"北京"、"上海"、"广州"等。

    Returns:
        格式化的地点搜索结果，包含地点名称、地址、评分、价格、营业时间等信息。
    """
    result = search_poi(query, city, settings.amap_api_key)
    return format_poi_response(result)


AVAILABLE_TOOLS = [query_weather, search_places]

TRAVEL_SYSTEM_PROMPT = (
    settings.travel_system_prompt + "\n\n"
    "你拥有以下能力：\n"
    "1. 实时天气查询：当用户询问天气相关问题时，请直接根据提供的实时天气数据回答。\n"
    "2. 地点搜索：当用户询问餐厅、景点、酒店等地点相关问题时，请使用地点搜索功能获取相关信息。\n"
    "数据会在系统提示词末尾提供，请基于这些数据回答用户问题。"
)


class LLMService:
    """旅游助手业务服务 — 唯一对外调用入口"""

    @staticmethod
    def build_message(text: str) -> HumanMessage:
        return HumanMessage(content=text)

    @staticmethod
    def _convert_messages(input_messages: List[Dict[str, str]]) -> List[BaseMessage]:
        messages: List[BaseMessage] = []
        for msg in input_messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            if role == "system":
                messages.append(SystemMessage(content=content))
            elif role == "assistant":
                messages.append(AIMessage(content=content))
            else:
                messages.append(HumanMessage(content=content))
        return messages

    @staticmethod
    def _ensure_system_prompt(
        messages: List[BaseMessage],
        system_prompt: Optional[str] = None
    ) -> List[BaseMessage]:
        prompt = system_prompt or TRAVEL_SYSTEM_PROMPT

        if messages and messages[0].type == "system":
            if system_prompt:
                messages[0] = SystemMessage(content=system_prompt)
            return messages

        messages.insert(0, SystemMessage(content=prompt))
        return messages

    @staticmethod
    def _execute_tool_calls(ai_message: AIMessage) -> List[ToolMessage]:
        tool_messages: List[ToolMessage] = []
        for tc in ai_message.tool_calls:
            tool_name = tc.get("name", "")
            tool_args = tc.get("args", {})
            tool_id = tc.get("id", "")

            logger.info(f"执行工具调用: {tool_name}({tool_args})")

            if tool_name == "query_weather":
                city = tool_args.get("city", "")
                result = query_weather.invoke({"city": city})
                tool_messages.append(ToolMessage(content=result, tool_call_id=tool_id))
            else:
                tool_messages.append(
                    ToolMessage(content=f"未知工具: {tool_name}", tool_call_id=tool_id)
                )

        return tool_messages

    @staticmethod
    def _extract_usage(result: AIMessage) -> Dict[str, Any]:
        usage = {}
        if hasattr(result, "response_metadata") and result.response_metadata:
            token_usage = result.response_metadata.get("token_usage", {})
            if token_usage:
                usage = {
                    "prompt_tokens": token_usage.get("prompt_tokens", 0),
                    "completion_tokens": token_usage.get("completion_tokens", 0),
                    "total_tokens": token_usage.get("total_tokens", 0),
                }
        return usage

    @staticmethod
    def _detect_missing_city(messages: List[Dict[str, str]]) -> bool:
        if not messages:
            return False

        last_msg = messages[-1]
        content = last_msg.get("content", "")
        is_weather, city, needs_city = analyze_weather_intent(content)

        if needs_city:
            for msg in reversed(messages[:-1]):
                prev_city = extract_city(msg.get("content", ""))
                if prev_city:
                    return False
            return True

        return False

    @staticmethod
    def _build_city_prompt() -> str:
        return """
用户想查询天气，但没有提到具体城市。请友好地追问用户想查询哪个城市的天气。
可以提供一些热门城市选项供用户参考，例如：北京、上海、广州、深圳、杭州、成都、西安、南京等。
保持回复简短友好，使用自然的口语化表达。
"""

    @staticmethod
    def _auto_fetch_weather(messages: List[Dict[str, str]]) -> Optional[str]:
        if not messages:
            return None

        last_msg = messages[-1]
        content = last_msg.get("content", "")

        is_weather, city, needs_city = analyze_weather_intent(content)

        if not is_weather:
            return None

        if needs_city:
            for msg in reversed(messages[:-1]):
                prev_city = extract_city(msg.get("content", ""))
                if prev_city:
                    city = prev_city
                    break
            if not city:
                return None

        logger.info(f"自动检测到天气查询: city={city}")
        result = get_weather(city, settings.qweather_api_key)

        if result["success"]:
            return "\n\n【实时天气数据 — 请基于此回答用户】\n" + format_weather_response(result) + "\n\n"
        else:
            logger.warning(f"天气查询失败: {result.get('error')}")
            return f"\n\n【天气查询失败】\n城市「{city}」天气查询失败：{result.get('error', '未知错误')}。请直接告诉用户天气查询失败的原因，并建议用户稍后重试。\n\n"

    @staticmethod
    def _auto_fetch_poi(messages: List[Dict[str, str]]) -> Optional[str]:
        if not messages:
            return None

        last_msg = messages[-1]
        content = last_msg.get("content", "")

        is_poi = analyze_poi_intent(content)
        if not is_poi:
            return None

        city = extract_city(content)
        if not city:
            for msg in reversed(messages[:-1]):
                prev_city = extract_city(msg.get("content", ""))
                if prev_city:
                    city = prev_city
                    break
            if not city:
                return None

        logger.info(f"自动检测到POI搜索: query={content}, city={city}")
        result = search_poi(content, city, settings.amap_api_key)

        if result["success"]:
            return "\n\n【地点搜索数据 — 请基于此回答用户】\n" + format_poi_response(result) + "\n\n"
        else:
            logger.warning(f"POI搜索失败: {result.get('error')}")
            return f"\n\n【地点搜索失败】\n在「{city}」搜索「{content}」失败：{result.get('error', '未知错误')}。请直接告诉用户搜索失败的原因。\n\n"

    @staticmethod
    def chat_sync(
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None
    ) -> Dict[str, Any]:
        try:
            if LLMService._detect_missing_city(messages):
                llm = TokenHubLLMFactory.get_llm_instance()
                prompt = SystemMessage(content=TRAVEL_SYSTEM_PROMPT + "\n\n" + LLMService._build_city_prompt())
                user_msg = HumanMessage(content=messages[-1]["content"])
                result = llm.invoke([prompt, user_msg])
                return {
                    "success": True,
                    "data": {
                        "content": result.content if hasattr(result, "content") else str(result),
                        "model": settings.model_name,
                        "usage": {},
                        "is_clarification": True,
                    }
                }

            weather_data = LLMService._auto_fetch_weather(messages)
            if weather_data:
                return {
                    "success": True,
                    "data": {
                        "content": weather_data.replace("【实时天气数据 — 请基于此回答用户】\n", ""),
                        "model": settings.model_name,
                        "usage": {},
                    }
                }

            poi_data = LLMService._auto_fetch_poi(messages)
            if poi_data:
                return {
                    "success": True,
                    "data": {
                        "content": poi_data.replace("【地点搜索数据 — 请基于此回答用户】\n", ""),
                        "model": settings.model_name,
                        "usage": {},
                    }
                }

            converted = LLMService._convert_messages(messages)
            converted = LLMService._ensure_system_prompt(converted, system_prompt)

            llm = TokenHubLLMFactory.get_llm_instance()
            result = llm.invoke(converted)

            usage = LLMService._extract_usage(result)

            return {
                "success": True,
                "data": {
                    "content": result.content if hasattr(result, "content") else str(result),
                    "model": settings.model_name,
                    "usage": usage,
                }
            }
        except (LLMNetworkError, LLMAuthError, LLMQuotaError, LLMParamError, LLMServerError) as e:
            logger.warning(f"chat_sync 业务异常: {e.error_code} - {e}")
            return {
                "success": False,
                "error_code": e.error_code,
                "msg": str(e),
                "solution": e.solution,
            }
        except Exception as e:
            logger.error(f"chat_sync 未知异常: {e}", exc_info=True)
            return {
                "success": False,
                "error_code": "LLM_UNKNOWN_ERROR",
                "msg": str(e),
                "solution": "请联系技术支持",
            }

    @staticmethod
    def chat_stream(
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None
    ) -> Generator[ServerSentEvent, None, None]:
        try:
            if LLMService._detect_missing_city(messages):
                llm = TokenHubLLMFactory.get_llm_instance()
                prompt = SystemMessage(content=TRAVEL_SYSTEM_PROMPT + "\n\n" + LLMService._build_city_prompt())
                user_msg = HumanMessage(content=messages[-1]["content"])

                index = 0
                for chunk in llm.stream([prompt, user_msg]):
                    delta = chunk.content if hasattr(chunk, "content") else ""
                    if delta:
                        yield ServerSentEvent(
                            data=json.dumps({"delta": delta, "index": index, "is_clarification": True}, ensure_ascii=False)
                        )
                        index += 1

                yield ServerSentEvent(
                    data=json.dumps({"done": True, "usage": {}, "model": settings.model_name})
                )
                return

            weather_data = LLMService._auto_fetch_weather(messages)
            if weather_data:
                content = weather_data.replace("【实时天气数据 — 请基于此回答用户】\n", "")
                for i in range(0, len(content), 30):
                    chunk = content[i:i+30]
                    yield ServerSentEvent(
                        data=json.dumps({"delta": chunk, "index": i}, ensure_ascii=False)
                    )
                yield ServerSentEvent(
                    data=json.dumps({"done": True, "usage": {}, "model": settings.model_name})
                )
                return

            poi_data = LLMService._auto_fetch_poi(messages)
            if poi_data:
                content = poi_data.replace("【地点搜索数据 — 请基于此回答用户】\n", "")
                for i in range(0, len(content), 30):
                    chunk = content[i:i+30]
                    yield ServerSentEvent(
                        data=json.dumps({"delta": chunk, "index": i}, ensure_ascii=False)
                    )
                yield ServerSentEvent(
                    data=json.dumps({"done": True, "usage": {}, "model": settings.model_name})
                )
                return

            converted = LLMService._convert_messages(messages)
            converted = LLMService._ensure_system_prompt(converted, system_prompt)

            llm = TokenHubLLMFactory.get_llm_instance()
            index = 0
            for chunk in llm.stream(converted):
                delta = chunk.content if hasattr(chunk, "content") else ""
                if delta:
                    yield ServerSentEvent(
                        data=json.dumps({"delta": delta, "index": index}, ensure_ascii=False)
                    )
                    index += 1

            yield ServerSentEvent(
                data=json.dumps({"done": True, "usage": {}, "model": settings.model_name})
            )

        except (LLMNetworkError, LLMAuthError, LLMQuotaError, LLMParamError, LLMServerError) as e:
            logger.warning(f"chat_stream 业务异常: {e.error_code} - {e}")
            yield ServerSentEvent(
                data=json.dumps({
                    "error": True,
                    "error_code": e.error_code,
                    "msg": str(e),
                    "solution": e.solution,
                }, ensure_ascii=False)
            )
        except Exception as e:
            logger.error(f"chat_stream 未知异常: {e}", exc_info=True)
            yield ServerSentEvent(
                data=json.dumps({
                    "error": True,
                    "error_code": "LLM_UNKNOWN_ERROR",
                    "msg": str(e),
                }, ensure_ascii=False)
            )