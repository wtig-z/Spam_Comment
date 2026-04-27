import sys, os, json, grpc
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import time
import app.proto.watercomment_pb2 as pb2
import app.proto.watercomment_pb2_grpc as pb2_grpc

# ------------------ 1. 业务数据（新版：山中小院 + 视频） ------------------
biz_item = {
    
      "AIIdentity": "设计师",
      "AIStyle": "专业",
      "HistoryComments": [],
      "MainContent": "宋代美学",
      "Pictures": "",
      "Title": "110平宋式美学，有这古韵的家谁还想出门",
      "UploadType": "1",
      "VideoUrl": "https://img.aiiiin.com/ai/communalVideo/2025-08-27/c53d93ca248f443fb75a8b49afc1e283.mp4",
      
}

# ------------------ 2. 构建 reqData ------------------
req_data = {
    "request_id": "test_003",
    "prompt_type": "video",   # 明确告诉后端走视频分支
    "comment_cnt": "9",
    **biz_item,
    
}

# ------------------ 3. gRPC 调用 ------------------
def test_service():
    start_time = time.time()
    with grpc.insecure_channel('192.168.1.179:17101') as ch:
        stub = pb2_grpc.watercommentServiceStub(ch)

        req = pb2.Request(
            modelName="watercomment",
            reqData=json.dumps(req_data, ensure_ascii=False)
        )

        try:
            resp = stub.watercommentService(req)
            print("data :", resp.data)
            print("ts   :", resp.timestamp)
        except Exception as e:
            print("call error:", e)
    end_time = time.time()
    print("time :", end_time - start_time)


if __name__ == "__main__":
    test_service()