# app/services/water_comment.py
import PIL.Image
PIL.Image.ANTIALIAS = PIL.Image.LANCZOS
import time
import json
import re
from app.services.base import TaskStrategy
from app.config.server import (
    service_name,
    glm_api_key,
    glm_prompt_generator_multimodal,
)
from tool.video_utils import compress_video
from tool.glmv_utils import ask_glm
from tool.logging_utils import log_processing_result
from app.exceptions.exceptions import PromptPolishException
from tool.video_utils import download_to_tmp
import logging
from moviepy.editor import VideoFileClip, AudioFileClip
logger = logging.getLogger(service_name)


def remove_markdown(text: str) -> str:
    """去除 Markdown 标记"""
    text = re.sub(r'^#{1,6}\s+', '', text, flags=re.MULTILINE)
    text = re.sub(r'\*\*|__', '', text)
    text = re.sub(r'\*|_', '', text)
    text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)
    text = re.sub(r'!\[([^\]]*)\]\([^)]+\)', '', text)
    text = re.sub(r'^\s*[-*+]\s+', '', text, flags=re.MULTILINE)
    return text

def remove_code_fences(text: str) -> str:
    """去除可能的代码块围栏，例如 ```json ... ``` 或 ``` ... ```"""
    # 去掉三反引号包裹
    text = re.sub(r"^```[a-zA-Z]*\n", "", text.strip())
    text = re.sub(r"\n```$", "", text)
    return text.strip()

def extract_json_snippet(text: str) -> str | None:
    """从文本中尽力提取第一个 JSON 对象或数组片段"""
    # 优先匹配对象
    obj_match = re.search(r"\{[\s\S]*\}", text)
    if obj_match:
        return obj_match.group(0)
    # 退而求其次匹配数组
    arr_match = re.search(r"\[[\s\S]*\]", text)
    if arr_match:
        return arr_match.group(0)
    return None


class WaterCommentService(TaskStrategy):
    """图文 / 视频 评论生成服务"""

    def __init__(self):
        # 不再创建关键帧目录
        logger.info("WaterCommentService initialized")

    # ---------- 私有工具 ----------
    def _build_text(self, data: dict) -> str:
        
        title = data.get("Title", "").strip()
        content = data.get("MainContent", "").strip()
        tags = data.get("Title", "").strip()
        space_type = data.get("space_type", "家居").strip()

        lines = []
        if space_type:
            lines.append(f"空间类型：{space_type}")
        if title:
            lines.append(f"标题：{title}")
        if content:
            lines.append(f"描述：{content}")
        if tags and tags != title:
            lines.append(f"标签：{tags}")
        return "\n".join(lines) if lines else "分享一组美图"

    def _get_comment_count(self, data: dict) -> int:
        """默认 15 条，允许客户端 0~50 之间任意整数"""
        cnt = data.get("comment_cnt", 15)
        return max(1, min( 1000, int(cnt)))      # 做一层保护，防止异常值
    # ---------- 统一入口 ----------
    def execute(self, req_data: dict) -> str:
        content_type = req_data.get("content_type", "")
        video_url  = req_data.get("video_url", "")
        video_path = req_data.get("video_path", "")
        prompt_type = req_data.get("prompt_type", "")

        # 新增：要求GLM输出指定的JSON结构
        json_format_instruction = (
            "请以如下JSON键值对格式输出结果：\n"
            '{\n'
            '  "data": [\n'
            '    {\n'
            '      "identity": "普通用户",\n'
            '      "type": "生活化轻夸",\n'
            '      "content": "评论内容1"\n'
            '    },\n'
            '    {\n'
            '      "identity": "设计师",\n'
            '      "type": "生活化轻夸",\n'
            '      "content": "评论内容2"\n'
            '    }\n'
            '    // ... 其余评论 ...\n'
            '  ]\n'
            '}\n'
            "不要输出markdown，不要解释。"
        )

        # 记录初始时间：
        start_time = time.time()
        logger.info(f"A任务开始时间：{start_time}", extra={"service": service_name, "context": json.dumps({"start_time": start_time})})
        # 1) 视频分支：直接把视频 URL / 本地路径交给 GLM
        if content_type == "video" or video_url or video_path or prompt_type == "video":
            # 新增：视频压缩逻辑
            source_path = None
            if req_data.get("video_path"):
                source_path = req_data["video_path"]
            elif req_data.get("VideoUrl"):
                
                logger.info("开始下载视频", extra={"service": service_name, "context": json.dumps({"video_url": req_data.get("VideoUrl", "")})})
                download_start_time = time.time()
                source_path = download_to_tmp(req_data["VideoUrl"])
                download_end_time = time.time()
                logger.info("下载结束", extra={"service": service_name, "context": json.dumps({
                    "video_url": req_data.get("VideoUrl", ""),
                    "download_duration": download_end_time - download_start_time,
                    "download_start_time": download_start_time,
                    "download_end_time": download_end_time
                })})
            # 记录下载时间：
            download_time = time.time()
            logger.info(f"下载时间：{download_time}-{ download_start_time}", extra={"service": service_name, "context": json.dumps({"download_time": download_time})})

            compressed_path = None
            if source_path:
                start_time = time.time()
                logger.info(f"开始压缩视频：{start_time}", extra={"service": service_name, "context": json.dumps({"start_time": start_time})})
                # 二选一：要么按比例缩放，要么指定码率
                # 二选一：要么按比例缩放，要么指定码率compressed_path = compress_video(source_path, scale=0.1)  # 或 bitrate="300k"
                video_clip = VideoFileClip(source_path)
                audio_clip =video_clip.audio
                video_clip_resized =video_clip.resize((50,10))
                video_clip_resized = video_clip_resized.set_audio(audio_clip)
                compressed_path = video_clip_resized.write_videofile(source_path.replace(".mp4", "_compressed.mp4"))
                logger.info("视频已压缩", extra={"service": service_name, "context": json.dumps({"compressed_path": compressed_path})})
                time_end = time.time()
                logger.info(f"压缩时间：{time_end}-{start_time}", extra={"service": service_name, "context": json.dumps({"time_end": time_end})})
            comment_cnt = self._get_comment_count(req_data)
            # 告知模型所用的视频为压缩后的本地文件路径，便于后续多模态接口或人工核查
            extra_video_note = f"\n视频文件（已压缩）：{compressed_path}" if compressed_path else ""

            prompt = (
                glm_prompt_generator_multimodal.format(
                    user_text=self._build_text(req_data) or req_data.get("text", ""),
                    img_url="",
                    comment_cnt=comment_cnt,
                )
                + f"\n本次需要生成 {comment_cnt} 条评论。"
                + extra_video_note
                + "\n"
                + json_format_instruction
            )
            #生成的提示词打印   
            logger.info(f"生成的提示词：{prompt}", extra={"service": service_name, "context": json.dumps({"prompt": prompt})})
        # 2) 图文分支
        else:
            start_time = time.time()
            logger.info(f"图文任务开始时间：{start_time}", extra={"service": service_name, "context": json.dumps({"start_time": start_time})})
            text = self._build_text(req_data)
            if not text:
                text = req_data.get("text", "")
            if not text:
                raise ValueError("未提供文本（text 字段为空）")

            comment_cnt = self._get_comment_count(req_data)
            prompt = (
                glm_prompt_generator_multimodal.format(
                    user_text=text,
                    img_url=req_data.get("img_url", ""),
                    comment_cnt=comment_cnt,
                )
                + f"\n本次需要生成 {comment_cnt} 条评论。"
                + "\n"
                + json_format_instruction
            )
            generate_time = time.time()
            logger.info(f"图文任务生成时间：{generate_time}", extra={"service": service_name, "context": json.dumps({"generate_time": generate_time})})
        try:
            log_processing_result(logger, service_name, req_data.get("request_id"), prompt, "成功收到 prompt_generator 请求")
            glm_start_time = time.time()
            result = ask_glm(api_key=glm_api_key, user_prompt=prompt)
            glm_end_time = time.time()
            logger.info(
                f"大模型生成评论耗时：{glm_end_time - glm_start_time:.3f}秒",
                extra={
                    "service": service_name,
                    "context": json.dumps({
                        "glm_start_time": glm_start_time,
                        "glm_end_time": glm_end_time,
                        "glm_duration": glm_end_time - glm_start_time
                    })
                }
            )
            if not result or not str(result).strip():
                raise PromptPolishException("GLM返回为空", cause=ValueError("empty result"))

            # 预清洗
            cleaned = remove_markdown(str(result))
            cleaned = remove_code_fences(cleaned)

            # 直接尝试解析
            try:
                json_result = json.loads(cleaned)
            except Exception:
                # 尝试从文本中提取 JSON 片段
                snippet = extract_json_snippet(cleaned)
                if not snippet:
                    logger.error(f"GLM返回内容不是有效的JSON: {result}")
                    raise PromptPolishException("GLM返回内容不是有效的JSON", cause=ValueError("no json snippet found"))
                try:
                    json_result = json.loads(snippet)
                except Exception as e:
                    logger.error(f"GLM返回内容不是有效的JSON: {result}")
                    raise PromptPolishException("GLM返回内容不是有效的JSON", cause=e) from e

            log_processing_result(
                logger,
                service_name,
                req_data.get("request_id"),
                {"prompt": prompt, "result": json_result},
                "处理完成",
            )
            return json_result
        except Exception as e:
            raise PromptPolishException("提示词润色失败", cause=e) from e