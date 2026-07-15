# 1.py —— 旅游小助手启动入口
# 兼容旧版启动方式，实际逻辑已拆分到各模块

import sys
import os

# 确保项目根目录在 sys.path 中
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv
load_dotenv()

from config.settings import settings
import uvicorn


def main():
    """启动旅游小助手 Web 服务"""
    print()
    print("🧳" * 22)
    print("  旅游小助手 — AI 智能旅行规划服务")
    print("🧳" * 22)
    print()
    print(f"  🏗️  模型: {settings.model_name}")
    print(f"  🔗 接口: {settings.base_url}")
    print(f"  🔑 密钥: {settings.get_api_key_masked()}")
    print(f"  🌍 环境: {settings.env}")
    print()
    print(f"  🌐 前端页面: http://{settings.host}:{settings.port}/static/chat.html")
    print(f"  📚 API 文档: http://{settings.host}:{settings.port}/docs")
    print(f"  ❤️  健康检查: http://{settings.host}:{settings.port}/api/health")
    print()
    print("-" * 60)
    print()

    uvicorn.run(
        "api.main:app",
        host=settings.host,
        port=settings.port,
        reload=(settings.env == "dev"),
        log_level="info",
    )


if __name__ == "__main__":
    main()