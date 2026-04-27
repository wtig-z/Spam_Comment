# tool/video_utils.py
import os
import tempfile
import requests

def _ensure_ffmpeg_env():
    """确保 moviepy 能找到 ffmpeg，可使用 imageio-ffmpeg 自带二进制。"""
    try:
        import imageio_ffmpeg
        ffmpeg_path = imageio_ffmpeg.get_ffmpeg_exe()
        if ffmpeg_path and os.path.exists(ffmpeg_path):
            os.environ.setdefault("IMAGEIO_FFMPEG_EXE", ffmpeg_path)
    except Exception:
        # 忽略，让 moviepy 走系统 ffmpeg
        pass

def _import_video_file_clip():
    """延迟导入 VideoFileClip，避免服务启动时报错。"""
    _ensure_ffmpeg_env()
    try:
        from moviepy.editor import VideoFileClip  # type: ignore
        return VideoFileClip
    except Exception:
        try:
            from moviepy import VideoFileClip  # type: ignore
            return VideoFileClip
        except Exception as e:
            raise ModuleNotFoundError("moviepy 未安装或不可用，请安装 'moviepy' 和 'imageio-ffmpeg'") from e

def download_to_tmp(url: str, suffix: str = ".mp4") -> str:
    resp = requests.get(url, stream=True, timeout=30)
    resp.raise_for_status()
    fd, path = tempfile.mkstemp(suffix=suffix)
    with os.fdopen(fd, "wb") as f:
        for chunk in resp.iter_content(1024 * 512):
            if chunk:
                f.write(chunk)
    return path

def compress_video(input_path: str, output_path: str | None = None, scale: float | None = 0.5, bitrate: str | None = None) -> str:
    """
    - scale: 按比例缩放分辨率（如 0.5），更稳
    - bitrate: 指定目标码率（如 '300k'），更小
    至少传一个（优先按scale缩放；若两者都给，则先缩放再用码率写出）
    """
    is_url = isinstance(input_path, str) and input_path.startswith(("http://", "https://"))
    if not output_path:
        if is_url:
            # 直接从 URL 压缩到本地临时文件
            fd, tmp_path = tempfile.mkstemp(suffix=".mp4")
            os.close(fd)
            output_path = tmp_path
        else:
            root, ext = os.path.splitext(input_path)
            output_path = f"{root}_compressed{ext or '.mp4'}"

    VideoFileClip = _import_video_file_clip()
    with VideoFileClip(input_path) as clip:
        target = clip
        if scale and scale > 0 and scale < 1:
            target = target.resized(scale)
        write_args = {"codec": "libx264", "audio_codec": "aac"}
        if bitrate:
            write_args["bitrate"] = bitrate
        target.write_videofile(output_path, **write_args)
    return output_path