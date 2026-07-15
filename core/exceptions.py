# core/exceptions.py —— 自定义异常类
# 每种异常对应一个独立错误码 + 修复建议，便于前端展示

class LLMNetworkError(Exception):
    """网络超时 / 连接失败"""
    error_code = "LLM_NETWORK_ERROR"
    solution = "请检查网络连接，或调大 .env 中 LLM_TIMEOUT 配置"


class LLMAuthError(Exception):
    """API Key 无效 / 鉴权失败"""
    error_code = "LLM_AUTH_FAILED"
    solution = "请检查 .env 文件中 TOKENHUB_API_KEY 是否正确"


class LLMQuotaError(Exception):
    """额度耗尽 / 限流 429"""
    error_code = "LLM_QUOTA_EXCEEDED"
    solution = "TokenHub 套餐额度不足，请充值或稍后重试"


class LLMParamError(Exception):
    """入参格式非法"""
    error_code = "LLM_PARAM_INVALID"
    solution = "请检查消息格式是否正确"


class LLMServerError(Exception):
    """服务端 5xx 异常"""
    error_code = "LLM_SERVER_ERROR"
    solution = "TokenHub 服务端临时异常，请稍后重试"
