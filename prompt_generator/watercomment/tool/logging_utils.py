import json
import logging
import os
from logging.handlers import TimedRotatingFileHandler
import socket
import platform
import traceback

def get_local_ipv4():
    try:
        # 创建一个 UDP 套接字
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        # 连接到一个公共的 DNS 服务器（如 Google 的 8.8.8.8）
        s.connect(("8.8.8.8", 80))
        # 获取本机的 IPv4 地址
        local_ipv4 = s.getsockname()[0]
        s.close()
        return local_ipv4
    except Exception as e:
        print(f"Error fetching local IPv4: {e}")
        return None

def setup_logging(project_name, service_name="ai-backend"):
    """
    设置日志记录器。

    :param project_name: 项目名称，用于确定日志文件存储的目录
    :param service_name: 服务名称，默认为 "ai-backend"，用于指定日志记录器的名称和日志文件名
    :return: 配置好的日志记录器对象
    """
    # 定义日志文件存储的目录路径
    # 根据操作系统动态生成日志目录
    if platform.system() == "Windows": 
        #本地本地测试保存路径
        # 获取当前脚本所在目录
        current_dir = os.path.dirname(os.path.abspath(__file__))
        # 拼接项目文件夹下的 logs 目录
        log_dir = os.path.join(current_dir, 'logs', project_name)
    else:
        log_dir = f"/var/log/aiiiin/{project_name}"

    # 创建日志目录，如果目录已存在则不会报错
    os.makedirs(log_dir, exist_ok=True)
    
    # 拼接日志文件的完整路径
    log_file = os.path.join(log_dir, f"{service_name}.log")
    
    # 获取指定名称的日志记录器
    logger = logging.getLogger(service_name)

    # 设置日志记录器的日志级别为 INFO
    logger.setLevel(logging.INFO)

    # 确保所有日志记录都包含所需的扩展字段，避免 Formatter 缺少字段报错
    class _ExtraFieldFilter(logging.Filter):
        def filter(self, record):
            if not hasattr(record, "service"):
                record.service = service_name
            if not hasattr(record, "context"):
                record.context = json.dumps({})
            return True

    # 仅在未添加过相同过滤器时添加，避免重复
    has_filter = any(isinstance(f, _ExtraFieldFilter) for f in logger.filters)
    if not has_filter:
        logger.addFilter(_ExtraFieldFilter())
    
    ip=os.getenv("HOST", get_local_ipv4())
    port=os.getenv("PORT","NULL")

    # 提取 IP 和端口的实际值
    try:
        # 去掉括号和引号，提取实际的 IP 和端口
        ip = ip.strip("()").strip("'")
        port = port.strip("()").strip("'")
    except Exception as e:
        logging.error(f"Failed to extract IP or port: {e}")
        ip = "unknown"
        port = "unknown"


    formatter = logging.Formatter(f'{{"timestamp": "%(asctime)s", "level": "%(levelname)s", "service": "%(service)s", "ip": "{ip}", "port": "{port}", "message": "%(message)s", "context": %(context)s}}')
 
    # 创建一个按时间轮转的文件处理器，每天午夜轮转一次，保留最近 30 天的日志文件
    file_handler = TimedRotatingFileHandler(log_file, when="midnight", interval=1, backupCount=30)
    # 为文件处理器设置日志消息的格式化方式
    file_handler.setFormatter(formatter)
    # 将文件处理器添加到日志记录器中
    logger.addHandler(file_handler)

    # 创建一个控制台处理器，用于将日志消息输出到控制台
    console_handler = logging.StreamHandler()
    # 为控制台处理器设置日志消息的格式化方式
    console_handler.setFormatter(formatter) 
    # 将控制台处理器添加到日志记录器中
    logger.addHandler(console_handler)

    
    # 测试日志是否正确打印
    logger.info("Logger setup completed", extra={
        "service": service_name,  # 确保传递 service 字段
        "context": json.dumps({"service_name": service_name})  # 确保传递 context 字段
    })
  


    # 返回配置好的日志记录器对象
    return logger

def log_processing_result(logger, service, request_id, result, message, error=None):
    """
    记录处理结果到日志。

    :param logger: 日志记录器实例
    :param service: 服务名称
    :param request_id: 请求 ID
    :param result: 处理结果
    :param message: 日志消息
    :param error: 异常对象，默认为 None
    """
    context_data = {
        "request_id": request_id,
        "result": ""
    }

    if error:
        # 出错时添加 error 和 trace 信息
        result_data = { 
            "error": str(error),
            "trace": traceback.format_exc() 
        }

        context_data["result"] = result_data

        logger.error(message, extra={
            "service": service,
            "context": json.dumps(context_data, ensure_ascii=False)
        })
        return



    if isinstance(result, dict):
        context_data["result"] = result
    else:
        context_data["result"] = {"output": result}

    logger.info(message, extra={
        "service": service,
        "context": json.dumps(context_data, ensure_ascii=False)
    })



# # server.py 或 grpc_server.py
# from app.config.server import project_name, service_name
# from tool.logging_utils import setup_logging, log_processing_result
# # 初始化日志（只需要设置一次）
# logger = setup_logging(project_name=project_name, service_name=service_name)
# import logging
# logger = logging.getLogger(service_name)
# log_processing_result(logger, "ai-backend", request_id, {}, "Invalid JSON format", error=e)