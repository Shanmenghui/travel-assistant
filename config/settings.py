# config/settings.py —— 全局配置管理
# 使用 Pydantic BaseSettings 统一管理所有环境变量与模型参数
# 密钥仅通过 .env 文件注入，代码中禁止硬编码

import logging
import sys
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """全局配置单例，所有配置项均从环境变量 / .env 文件读取"""

    # === TokenHub 连接配置 ===
    api_key: SecretStr = Field(..., alias="TOKENHUB_API_KEY", description="TokenHub API 密钥")
    base_url: str = Field("https://tokenhub.tencentmaas.com/v1", alias="TOKENHUB_BASE_URL", description="TokenHub 接口地址")
    model_name: str = Field("kimi-k2.7-code", alias="TOKENHUB_MODEL", description="模型标识")

    # === LLM 调用参数 ===
    temperature: float = Field(1.0, alias="LLM_TEMPERATURE", description="生成随机性 (0-2)")
    max_tokens: int = Field(2000, alias="LLM_MAX_TOKENS", description="单次最大输出 token 数")
    timeout: int = Field(30, alias="LLM_TIMEOUT", description="请求超时秒数")
    retry_times: int = Field(3, alias="LLM_RETRY_NUM", description="网络异常重试次数")

    # === 运行环境 ===
    env: str = Field("dev", alias="RUN_ENV", description="运行环境: dev / prod")
    host: str = Field("0.0.0.0", alias="HOST", description="API 监听地址")
    port: int = Field(8000, alias="PORT", description="API 端口")

    # === 旅游助手默认系统提示词 ===
    travel_system_prompt: str = Field(
        default=(
            "你是一个专业的旅游助手，名字叫「小旅」，性格热情开朗、知识渊博。"
            "你擅长：\n"
            "1. 规划旅行路线（一日游、多日游、主题游）\n"
            "2. 推荐景点、美食、住宿和交通方式\n"
            "3. 提供出行注意事项、天气建议、预算估算\n"
            "4. 介绍目的地历史文化、风土人情\n"
            "请用中文回复，回复内容结构清晰、信息实用，"
            "适当使用 emoji 增加可读性，让用户感受到旅行的乐趣！"
        ),
        alias="TRAVEL_SYSTEM_PROMPT",
        description="旅游助手默认系统提示词"
    )

    weather_forecast_days: int = Field(
        5,
        alias="WEATHER_FORECAST_DAYS",
        description="天气预报天数 (1-16)"
    )
    weather_timeout: int = Field(
        10,
        alias="WEATHER_TIMEOUT",
        description="天气API请求超时秒数"
    )
    qweather_api_key: str = Field(
        "",
        alias="QWEATHER_API_KEY",
        description="和风天气API密钥（可选）"
    )
    amap_api_key: str = Field(
        "",
        alias="AMAP_API_KEY",
        description="高德地图API密钥(Key)，用于POI地点检索"
    )

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
    }

    def get_api_key_masked(self) -> str:
        """返回脱敏后的密钥（仅显示前6位），用于日志输出"""
        key = self.api_key.get_secret_value()
        if len(key) >= 6:
            return f"{key[:6]}***"
        return "***"

    def setup_logging(self) -> None:
        """根据运行环境配置全局日志等级与格式"""
        level = logging.DEBUG if self.env == "dev" else logging.INFO
        logging.basicConfig(
            level=level,
            format="[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s",
            handlers=[logging.StreamHandler(sys.stdout)]
        )


# 全局配置单例 — 项目唯一入口
settings = Settings()
settings.setup_logging()
