import json
import logging
import os
import socket
import platform
import traceback
from logging.handlers import TimedRotatingFileHandler

def get_local_ipv4():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception as e:
        raise e

def setup_logging(project_name, service_name="ai-backend"):
    """
    配置统一的日志格式与处理器，支持文件 + 控制台，按天滚动。
    """
    logger = logging.getLogger(service_name)
    if logger.handlers:
        return logger  # 避免重复初始化

    logger.setLevel(logging.INFO)

    class ExtraFieldFilter(logging.Filter):
        def filter(self, record):
            if not hasattr(record, "service"):
                record.service = service_name
            if not hasattr(record, "context"):
                record.context = json.dumps({})
            return True

    logger.addFilter(ExtraFieldFilter())

    # 动态设置日志目录
    if platform.system() == "Windows":
        current_dir = os.path.dirname(os.path.abspath(__file__))
        log_dir = os.path.join(current_dir, 'logs', project_name)
    else:
        log_dir = f"/var/log/aiiiin/{project_name}"
    os.makedirs(log_dir, exist_ok=True)

    log_file = os.path.join(log_dir, f"{service_name}.log")

    # 获取环境中 HOST/PORT 或自动解析
    ip = os.getenv("HOST", get_local_ipv4())
    port = os.getenv("PORT", "unknown")

    try:
        ip = ip.strip("()").strip("'")
        port = port.strip("()").strip("'")
    except Exception as e:
        ip, port = "unknown", "unknown"

    # 日志格式为 JSON 文本
    json_formatter = logging.Formatter(
        fmt=json.dumps({
            "timestamp": "%(asctime)s",
            "level": "%(levelname)s",
            "service": "%(service)s",
            "ip": ip,
            "port": port,
            "message": "%(message)s",
            "context": "%(context)s"
        }),
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    # 文件 handler（每天轮转）
    file_handler = TimedRotatingFileHandler(log_file, when="midnight", interval=1, backupCount=30, encoding="utf-8")
    file_handler.setFormatter(json_formatter)
    logger.addHandler(file_handler)

    # 控制台 handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(json_formatter)
    logger.addHandler(console_handler)

    # 测试输出
    logger.info("Logger setup completed", extra={
        "service": service_name,
        "context": json.dumps({"status": "initialized"})
    })

    return logger


def log_processing_result(logger, service, request_id, result, message, error=None):
    """
    统一输出结构化日志，支持异常 trace。
    """
    context_data = {
        "request_id": request_id,
        "result": {}
    }

    if error:
        context_data["result"] = {
            "error": str(error),
            "trace": traceback.format_exc()
        }
        logger.error(message, extra={
            "service": service,
            "context": json.dumps(context_data, ensure_ascii=False)
        })
        return

    context_data["result"] = result if isinstance(result, dict) else {"output": result}
    logger.info(message, extra={
        "service": service,
        "context": json.dumps(context_data, ensure_ascii=False)
    })
