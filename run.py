# run.py —— 旅游小助手一键启动入口
# python run.py 即可启动全部服务

import uvicorn
from config.settings import settings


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
        port=8080,
        reload=(settings.env == "dev"),
        log_level="info",
    )


if __name__ == "__main__":
    main()
