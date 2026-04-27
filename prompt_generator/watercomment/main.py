from concurrent import futures
import grpc
import app.proto.watercomment_pb2 as prompt_pb2
import app.proto.watercomment_pb2_grpc as prompt_pb2_grpc
from app.router.router import TaskDispatcher
# from app.strategies.strategy_warmup import warmup_all_strategies
from tool.logging_utils import setup_logging,log_processing_result
from app.config.server import project_name, service_name
from google.protobuf.timestamp_pb2 import Timestamp
import os
from tool.nacos_service import NacosService

logger = setup_logging(project_name=project_name, service_name=service_name)



class WaterCommentService(prompt_pb2_grpc.watercommentServiceServicer):
    def __init__(self):
        self.dispatcher = TaskDispatcher()

    def watercommentService(self, request, context):

        result = self.dispatcher.dispatch(
            task_type=request.modelName,
            raw_req_data=request.reqData
        )
        res = prompt_pb2.Response()
        res.resCode = str(result.get("resCode", "500"))
        res.resMsg = str(result.get("resMsg", "server error"))
        res.data = str(result.get("data", ""))
        ts = Timestamp()
        ts.GetCurrentTime()
        res.timestamp.CopyFrom(ts)
        return res

def serve():

    # enable_nacos = os.getenv("NACOS_ENABLE", "True").upper() == "TRUE"
    # if enable_nacos:
    #     nacos_service = NacosService()
    #     nacos_service.register_service()

    # warmup_all_strategies()

    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    prompt_pb2_grpc.add_watercommentServiceServicer_to_server(WaterCommentService(), server)
    server.add_insecure_port("0.0.0.0:17100")
    log_processing_result(logger, service_name, "111111", {}, "watercommentService gRPC Server 启动成功，监听端口 tcp://localhost:17100")
    server.start()
    server.wait_for_termination()

if __name__ == "__main__":
    serve()
