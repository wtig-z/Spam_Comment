import traceback

class BaseServiceException(Exception):
    """所有业务异常的基类，可以包含错误码、日志信息等"""
    def __init__(self, message: str, code: str = "500", cause=None):
        self.message = message
        self.code = code
        self.cause = cause
        self.trace = traceback.format_exc() if cause else None
        super().__init__(message)

    def __str__(self):
        return f"{self.code}: {self.message} (原始异常: {self.cause})\n堆栈信息: {self.trace}"

class ImageAnalysisException(BaseServiceException):
    """图像分析相关异常"""
    def __init__(self, message: str = "图像分析错误", code: str = "510", cause=None):
        super().__init__(message, code, cause)

class ConsultingException(BaseServiceException):
    """咨询类业务的异常"""
    def __init__(self, message: str = "咨询处理出错", code: str = "511", cause=None):
        super().__init__(message, code, cause)

class CopywritingException(BaseServiceException):
    """文案生成异常"""
    def __init__(self, message: str = "文案生成失败", code: str = "512", cause=None):
        super().__init__(message, code, cause)

class PromptPolishException(BaseServiceException):
    """提示词润色异常"""
    def __init__(self, message: str = "提示词润色失败", code: str = "513", cause=None):
        super().__init__(message, code, cause)


