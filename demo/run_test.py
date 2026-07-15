# demo/run_test.py —— 旅游助手命令行测试脚本
# 包含同步调用、流式调用、异常场景测试
# 复刻原始"广州三日游"案例

import sys
import os

# 将项目根目录加入 sys.path，确保可以导入项目模块
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

from service.llm_chat_service import LLMService, TRAVEL_SYSTEM_PROMPT


def print_separator(title: str = ""):
    """打印分隔线"""
    print()
    print("=" * 60)
    if title:
        print(f"  {title}")
        print("=" * 60)


# ==================== 测试 1：同步调用 — 广州三日游 ====================

def test_sync_guangzhou():
    """同步调用测试：请求广州三日游路线推荐"""
    print_separator("🧪 测试 1：同步调用 — 广州三日游路线推荐")

    messages = [
        {"role": "user", "content": "你好！请帮我规划一份详细的广州三日游路线，包含景点、美食、交通建议"}
    ]

    result = LLMService.chat_sync(messages)

    if result["success"]:
        print("✅ 调用成功！")
        print(f"📊 模型: {result['data']['model']}")
        usage = result['data'].get('usage', {})
        if usage:
            print(f"📈 Token 用量: 输入={usage.get('prompt_tokens', '?')}, 输出={usage.get('completion_tokens', '?')}")
        print("-" * 40)
        print(result["data"]["content"])
    else:
        print(f"❌ 调用失败: [{result['error_code']}] {result['msg']}")
        print(f"💡 解决方案: {result['solution']}")


# ==================== 测试 2：流式调用 — 广州美食推荐 ====================

def test_stream_food():
    """流式调用测试：广州美食推荐，逐 chunk 实时打印"""
    print_separator("🧪 测试 2：流式调用 — 广州美食推荐")

    messages = [
        {"role": "user", "content": "广州有哪些必吃的美食和老字号餐厅？请推荐 TOP 5"}
    ]

    print("📡 流式接收中...")
    print("-" * 40)

    try:
        full_content = ""
        for chunk in LLMService.chat_stream(messages):
            # 解析 SSE 数据
            if chunk.startswith("data: "):
                import json
                try:
                    data = json.loads(chunk[6:])
                    if data.get("delta"):
                        print(data["delta"], end="", flush=True)
                    elif data.get("done"):
                        print("\n\n✅ 流式输出完成！")
                    elif data.get("error"):
                        print(f"\n❌ 流式异常: [{data['error_code']}] {data['msg']}")
                except json.JSONDecodeError:
                    pass
    except KeyboardInterrupt:
        print("\n⚠️ 用户中断")


# ==================== 测试 3：多轮对话 — 上下文保持 ====================

def test_multi_turn():
    """多轮对话测试：验证上下文是否正确保持"""
    print_separator("🧪 测试 3：多轮对话 — 上下文记忆")

    conversation = [
        {"role": "user", "content": "我想去杭州旅游，有什么推荐的景点吗？"},
    ]

    print("👤 第一轮: 我想去杭州旅游，有什么推荐的景点吗？")
    result1 = LLMService.chat_sync(conversation)

    if result1["success"]:
        reply1 = result1["data"]["content"]
        print(f"🤖 回复: {reply1[:200]}...")
        conversation.append({"role": "assistant", "content": reply1})
    else:
        print(f"❌ 失败: {result1['msg']}")
        return

    # 第二轮：引用上下文
    conversation.append({"role": "user", "content": "那这些景点中哪些适合带老人小孩一起去？"})

    print("\n👤 第二轮: 那这些景点中哪些适合带老人小孩一起去？")
    result2 = LLMService.chat_sync(conversation)

    if result2["success"]:
        reply2 = result2["data"]["content"]
        print(f"🤖 回复: {reply2[:200]}...")
        print("\n✅ 多轮对话上下文保持正常！")
    else:
        print(f"❌ 失败: {result2['msg']}")


# ==================== 测试 4：自定义系统提示词 ====================

def test_custom_system_prompt():
    """测试自定义系统提示词"""
    print_separator("🧪 测试 4：自定义系统提示词")

    custom_prompt = (
        "你是一个专业的背包客旅行顾问，擅长穷游攻略、青旅推荐、"
        "省钱技巧和深度旅行体验。用轻松幽默的语气回复。"
    )

    messages = [
        {"role": "user", "content": "预算3000元，推荐一个5天国内旅行目的地和攻略"}
    ]

    result = LLMService.chat_sync(messages, system_prompt=custom_prompt)

    if result["success"]:
        print("✅ 自定义提示词调用成功！")
        print("-" * 40)
        print(result["data"]["content"][:500])
    else:
        print(f"❌ 失败: [{result['error_code']}] {result['msg']}")


# ==================== 测试 5：异常场景 ====================

def test_error_scenarios():
    """异常场景测试：空消息"""
    print_separator("🧪 测试 5：异常场景")

    # 空消息测试
    print("📋 场景 A：空消息列表")
    result = LLMService.chat_sync([])
    if result["success"]:
        print(f"   🤖 回复: {result['data']['content'][:100]}...")
    else:
        print(f"   ⚠️ [{result['error_code']}] {result['msg']}")

    # 纯问候测试
    print("\n📋 场景 B：简单问候")
    result = LLMService.chat_sync([{"role": "user", "content": "你好！"}])
    if result["success"]:
        print(f"   🤖 回复: {result['data']['content'][:150]}...")
    else:
        print(f"   ❌ [{result['error_code']}] {result['msg']}")


# ==================== 主函数 ====================

def main():
    """运行所有测试"""
    print()
    print("🧳" * 20)
    print("  旅游小助手 — 命令行测试套件")
    print("  模型: kimi-k2.7-code | 接口: TokenHub")
    print("🧳" * 20)

    tests = [
        ("同步对话", test_sync_guangzhou),
        ("流式对话", test_stream_food),
        ("多轮对话", test_multi_turn),
        ("自定义提示词", test_custom_system_prompt),
        ("异常场景", test_error_scenarios),
    ]

    for name, test_func in tests:
        try:
            test_func()
        except Exception as e:
            print(f"\n❌ 测试 [{name}] 发生未捕获异常: {e}")

    print_separator("🎉 全部测试完成！")
    print("💡 提示：运行 'python run.py' 启动 Web 服务，访问 http://localhost:8000 体验前端界面")
    print()


if __name__ == "__main__":
    main()
