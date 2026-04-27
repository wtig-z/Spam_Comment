import json
import traceback
from app.services.watercomment import WaterCommentService
from app.config.server import project_name, service_name
from tool.logging_utils import  log_processing_result
from app.exceptions.exceptions import BaseServiceException
import logging
logger = logging.getLogger(service_name)



class TaskDispatcher:
    def __init__(self):
        self._services = {
            "watercomment": WaterCommentService()
        }

    def dispatch(self, task_type: str, raw_req_data: str) -> dict:
        response = {"resCode": "500", "resMsg": "server error", "data": ""}
        request_id_for_log = "000000"
        try:

            if not raw_req_data:
                log_processing_result(logger, service_name, request_id_for_log, {}, "Invalid JSON format", error=ValueError("reqData 不能为空"))
                raise ValueError("reqData 不能为空")
                
            req_dict = json.loads(raw_req_data)
            request_id_for_log = req_dict.get("request_id", "000000")

            if not req_dict.get("request_id"):
                log_processing_result(logger, service_name, request_id_for_log, {}, "Invalid JSON format", error=ValueError("reqData 中缺少 request_id"))
                raise ValueError("reqData 中缺少 request_id")

            if task_type not in self._services:
                log_processing_result(logger, service_name, request_id_for_log, {}, "invalid input", error=KeyError(f"未知任务类型: {task_type}"))
                raise KeyError(f"未知任务类型: {task_type}")

            strategy = self._services[task_type]
            # 收到请求并记录日志，日志在对应的strategy中处理
            result_text = strategy.execute(req_dict)

            response["resCode"] = "200"
            response["resMsg"] = "success"
            # 兼容返回为字符串或字典，避免生成 {"text": {"text": ...}}
            if isinstance(result_text, dict):
                response["data"] = json.dumps(result_text, ensure_ascii=False)
            else:
                response["data"] = json.dumps({"text": result_text}, ensure_ascii=False)

        except BaseServiceException as e:
            # 处理自定义异常，响应自定义错误信息与日志记录原始错误信息
            response["resCode"] = e.code
            response["resMsg"] = e.message
            response["data"] = json.dumps(str(e), ensure_ascii=False)
            log_processing_result(logger, service_name, request_id_for_log, {}, "功能异常", error=e.cause)
        except ValueError as e:
            response["resCode"] = "400"
            response["resMsg"] = "invalid input 1"
            response["data"] = json.dumps(str(e), ensure_ascii=False)
            print(f"Error task execution: {e}")
            log_processing_result(logger, service_name, request_id_for_log, {}, "invalid input", error=e)
        except KeyError as e:
            response["resCode"] = "400"
            response["resMsg"] = "invalid input 2"
            response["data"] = json.dumps(str(e), ensure_ascii=False)
            print(f"Error execution: {e}")
            log_processing_result(logger, service_name, request_id_for_log, {}, "invalid input", error=e)
        except Exception as e:
            traceback.print_exc()
            safe_error = str(e) 
            response["resMsg"] = "server error"
            response["data"] = safe_error[:10000]
            log_processing_result(logger, service_name, request_id_for_log, {}, "server error", error=e)

        return response
