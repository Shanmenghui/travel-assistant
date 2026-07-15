# 🧳 旅游小助手 — AI 智能旅行规划

基于 **FastAPI + LangChain** 的智能旅游助手，支持高德地图 POI 地点检索、实时天气查询和 SSE 流式对话。

## ✨ 功能

- 🤖 **AI 对话** — 基于 TokenHub LLM（Kimi K2.7）的旅游规划助手
- 🗺️ **地点搜索** — 高德地图 POI 检索，支持餐厅/酒店/景点等
- 🌤️ **天气查询** — 和风天气 API，支持当前天气 + 未来 5 天预报
- 📡 **流式输出** — SSE（Server-Sent Events）实时推送 AI 回复
- 🎨 **暗色主题** — 前端支持亮色/暗色切换
- 🔧 **工具调用** — LangChain Tool 机制，AI 自动决定何时调用外部 API

## 🚀 快速开始

### 环境要求

- Python 3.10+
- pip

### 安装

```bash
# 克隆项目
git clone https://github.com/Shanmenghui/travel-assistant.git
cd travel-assistant

# 创建虚拟环境
python -m venv .venv
source .venv/Scripts/activate  # Windows
# source .venv/bin/activate     # macOS/Linux

# 安装依赖
pip install -r requirements.txt
```

### 配置

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑 .env 填入你的 API 密钥
```

需要申请的 API Key：

| 服务 | 说明 | 地址 |
|------|------|------|
| TokenHub | LLM 大模型 | 腾讯内部 |
| 高德地图 | POI 地点检索 | [高德开放平台](https://console.amap.com/dev/key/app) |
| 和风天气 | 天气查询 | [和风天气](https://dev.qweather.com/) |

### 启动

```bash
python run.py
```

启动后访问：

| 地址 | 说明 |
|------|------|
| http://localhost:8000 | 前端对话页面 |
| http://localhost:8000/docs | Swagger API 文档 |
| http://localhost:8000/api/health | 健康检查 |

## 📁 项目结构

```
PythonProject/
├── api/                    # FastAPI 路由层
│   ├── main.py             # 应用入口、CORS、静态文件
│   └── routes/
│       └── chat.py         # /api/chat/sync、/api/chat/stream
├── config/                 # 配置管理
│   └── settings.py         # Pydantic Settings，从 .env 读取
├── core/                   # 核心模块
│   ├── exceptions.py       # 自定义异常
│   └── tokenhub_llm_factory.py  # LLM 工厂
├── service/                # 业务逻辑
│   └── llm_chat_service.py # 对话服务（自动识别意图 + 调用工具）
├── tools/                  # 工具函数
│   ├── baidu_map_tool.py   # 高德地图 POI 搜索
│   └── weather_tool.py     # 天气查询
├── static/                 # 前端静态文件
│   └── chat.html           # 对话界面
├── run.py                  # 一键启动入口
└── requirements.txt        # 依赖清单
```

## 🔌 API 接口

### 同步对话

```http
POST /api/chat/sync
Content-Type: application/json

{
  "messages": [
    {"role": "user", "content": "推荐北京宠物友好餐厅"}
  ]
}
```

### 流式对话（SSE）

```http
POST /api/chat/stream
Content-Type: application/json

{
  "messages": [
    {"role": "user", "content": "帮我规划广州三日游"}
  ]
}
```

### 天气查询

```http
GET /api/weather?city=北京
```

## 🛠️ 技术栈

| 技术 | 用途 |
|------|------|
| FastAPI | Web 框架 |
| LangChain | LLM 编排与工具调用 |
| TokenHub | 大语言模型（Kimi K2.7） |
| 高德地图 API | POI 地点检索 |
| 和风天气 API | 实时天气 |
| SSE | 流式响应 |
| Pydantic Settings | 配置管理 |

## 📄 License

MIT
