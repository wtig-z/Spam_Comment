## 项目概述  
水评论生成服务是一个基于 **GLM-4.5v** 大模型的 **gRPC 微服务**。  
输入：图文描述（文字 + 图片 URL）  
输出：15 条带身份标签的中文评论，零负面、不重复，P95 延迟 < 1.5 s。  
部署：单容器，GPU 6 GB，端口 17100（容器）→ 17101（宿主机）。

---

## 如何使用

### 1️⃣ 构建基础镜像（首次或改依赖时执行）

```bash
# 克隆源码
git clone <repo> watercomment && cd watercomment


# 构建并推送，版本号按需修改
docker build -t registry.cn-shenzhen.aliyuncs.com/aiiin/watercomment:1.0 .
docker push registry.cn-shenzhen.aliyuncs.com/aiiin/watercomment:1.0
```

构建产物：`base-1.0` 镜像，已包含 CUDA、Python 环境与依赖，**不含权重**。

---

### 2️⃣ 实际使用镜像（日常开发/上线）

```bash
# 1. 一键启动（自动拉取已发布镜像）
docker compose up -d watercomment1

# 2. 验证
python tests/test_client.py
# 看到 15 条评论即成功
```

如需更换权重或提示词，只需 **改配置 → 重启容器**，无需重新构建镜像。

---

## 接口调用方式

| 项目 | 说明 |
|---|---|
| 协议 | gRPC |
| 地址 | `grpc://<HOST>:17100` |
| 方法 | `watercommentService` |
| 请求 | `watercomment_pb2.Request` |

### 请求示例（Python）

```python
import json, grpc
import watercomment_pb2, watercomment_pb2_grpc

channel = grpc.insecure_channel('localhost:17100')
stub = watercomment_pb2_grpc.watercommentServiceStub(channel)

req_data = json.dumps({
    "text": "空间类型：家居，书房\n描述：12m悬浮书桌+隐藏灯带\n标签：极简，12平",
    "img_url": "https://example.com/pic.jpg",
    "prompt_type": "multimodal",
    "request_id": "dev_001"
}, ensure_ascii=False)

response = stub.watercommentService(
    watercomment_pb2.Request(modelName="watercomment", reqData=req_data)
)

# 解析结果
import json
comments = json.loads(response.data)["text"]
print(comments)        # list[dict]，15 条
```

### 返回示例

```json
[
  {"content":"悬浮书桌太酷了！","type":"生活化轻夸","identity":"普通用户"},
  {"content":"极简设计真高级！","type":"生活化轻夸","identity":"设计师"},
  ...
]
```

---

### 常见错误码

| 码 | 含义 | 解决 |
|---|---|---|
| 1001 | 模型权重缺失 | 检查挂载路径 |
| 1002 | 显存不足 | 降并发或换卡 |
| 1005 | 图片拉取失败 | 确认 URL 公网可达 |
| 1010 | 其他异常 | 看日志 `/var/log/aiiiin/watercomment.log` |