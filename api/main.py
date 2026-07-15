# api/main.py —— FastAPI 应用入口
# 创建 FastAPI 实例、配置 CORS、挂载静态文件、注册路由

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from config.settings import settings
from api.routes.chat import router as chat_router, weather_router

# ======================== FastAPI 应用实例 ========================

app = FastAPI(
    title="🏖️ 旅游小助手 API",
    description=f"基于腾讯 TokenHub ({settings.model_name}) 的智能旅游助手对话服务",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# ======================== CORS 中间件 ========================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 开发阶段允许所有来源，生产环境应限制
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ======================== 注册路由 ========================

app.include_router(chat_router)
app.include_router(weather_router)

# ======================== 健康检查 ========================


@app.get("/api/health", summary="健康检查", tags=["health"])
async def health_check():
    """返回服务健康状态和当前模型信息"""
    return {
        "status": "ok",
        "model": settings.model_name,
        "env": settings.env,
    }


# ======================== 根路径 ========================


@app.get("/", summary="服务首页", tags=["root"])
async def root():
    """重定向到前端对话页面"""
    from fastapi.responses import RedirectResponse
    return RedirectResponse(url="/static/chat.html")


# ======================== 静态文件挂载 ========================

static_dir = Path(__file__).parent.parent / "static"
static_dir.mkdir(exist_ok=True)

# 将 static/ 目录挂载到 /static 路径
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")
