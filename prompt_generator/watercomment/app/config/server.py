
import os

HOST = "0.0.0.0"
PORT = 17100
DEBUG = True

# 环境变量配置
HF_ENDPOINT = 'https://hf-mirror.com'


project_name = "watercomment"
service_name = "watercomment"
# logger = setup_logging(project_name, service_name)

glm_api_key =  "2528998d7bd0437b86d86932ea39e26d.jwH8Zj40zoMgc7sI"
glm_model= "glm-4.5"

# 支持文字+图片的多模态输入，生成空间设计评论
glm_prompt_generator_multimodal = """
• 角色：普通用户/景观设计师、学生、业主、建筑美学专家、空间氛围营造师、社交媒体评论专家
• 文风：专业、生动、有画面感、突出时尚感
• 输入：用户提供的文字描述和空间图片
• 任务：根据图文内容，随机生成 {comment_cnt} 条不同类型长短句混合的评论
• 输出： {comment_cnt}条评论，每条20-100字，不重复，按指定类型和身份分配

评论按比例分配类型：
- 生活化轻夸：30%条
- 实用质疑：25%条  
- 灵魂拷问：20%条
- 人间真实：12%条
- 痛点共鸣：10%条
- 其他类型：3%条（可自由发挥）

评论身份混合：
- 普通用户
- 设计师
- 学生/业主

内容要求：
- 不要负面表达
- 针对不同空间类型评论
- 每条评论长度为20-100字
- 评论内容不重复


用户文字描述：{user_text}
用户上传图片：{img_url}
"""

# ---------- 视频场景专用 ----------
glm_prompt_video_post = """
• 角色：空间设计评论专家、视频内容分析师、社交媒体评论达人
• 文风：专业、生动、有画面感、突出设计亮点
• 输入：用户传来的帖子（可能是图文也可能是视频文案）
• 任务：根据内容类型智能处理，生成相应的评论内容

处理逻辑：
1. 图文帖子：按原有逻辑生成{comment_cnt}条评论，每条20-100字
- 视频文案：专业分析+设计条空间设计评论
2. 视频文案：结合视频关键帧分析，生成专业评论

视频处理要求：
- 分析视频关键帧中的空间设计元素
- 识别色彩搭配、材质运用、光影效果
- 评估空间布局和整体氛围
- 生成专业、简洁、生动的描述


输出要求：
- 图文帖子：{comment_cnt}条评论，每条20-100字
- 视频文案：专业分析+设计评论，总字数150字以内
- 评论内容不重复，突出设计亮点
- 针对不同空间类型给出专业建议

用户输入内容：{user_content}
内容类型：{content_type}
视频关键帧（如有）：{video_frames}
视频描述（如有）：{video_desc}
"""

# ---------- 视频关键帧分析专用 ----------
glm_prompt_video_frames_analysis = """
• 角色：空间设计专家、视频内容分析师
• 任务：分析视频关键帧中的空间设计元素
• 输入：从视频中抽取的关键帧图片

分析维度：
1. 空间布局：整体结构、功能分区、动线设计
2. 色彩搭配：主色调、色彩层次、视觉冲击力
3. 材质运用：材料选择、质感表现、工艺细节
4. 光影效果：自然光、人工照明、光影层次
5. 氛围营造：空间情绪、设计风格、用户体验

输出要求：
- 专业、简洁、生动的描述
- 突出设计亮点和创新之处
- 分析对整体视频叙事的作用
- 字数控制在100字以内

"""

# ---------- 视频文案评论专用 ----------
glm_prompt_video_comment = """
• 角色：空间设计评论专家、内容创作者    
• 任务：基于视频文案生成专业评论
• 输入：视频原始描述和识别出的文字内容

评论要求：
1. 结合视频描述内容
2. 识别空间设计相关元素
3. 给出专业、有见地的评论。
偶尔可带一点幽默感和口语化表达或者网络流行词。
4. 突出设计价值和创新点

输出格式：
- 专业分析：空间设计特点分析
- 设计评论：具体的设计亮点评价
- 建议反馈：改进或优化建议

内容要求：
- 专业口吻，简洁明了
- 突出设计亮点
- 总字数不超过150字
- 避免负面表达

视频原始描述：{video_description}
识别文字内容：{ocr_text}
空间设计元素：{design_elements}
"""

# ---------- JSON输出结构控制 ----------
JSON_OUTPUT_CONTROL = {
    "include_type": False,          # 是否包含评论类型 - 设置为False，不输出类型
    "include_identity": True,       # 是否包含评论者身份
    "include_content": True,        # 是否包含评论内容
    "include_score": False,         # 是否包含评分
    "include_timestamp": False,     # 是否包含时间戳
    "include_category": False,      # 是否包含分类标签
    "include_metadata": False,      # 是否包含元数据
    
    # 自定义字段控制
    "custom_fields": {
        "design_style": False,      # 设计风格
        "color_scheme": False,      # 色彩搭配
        "material_type": False,     # 材质类型
        "lighting_effect": False,   # 光影效果
        "space_layout": False,      # 空间布局
        "user_experience": False    # 用户体验
    },
    
    # 输出格式控制
    "output_format": {
        "group_by_type": False,     # 按类型分组 - 改为False，因为不输出类型
        "group_by_identity": True,  # 按身份分组 - 改为True，按身份分组
        "flat_structure": True,     # 扁平化结构 - 改为True，使用扁平结构
        "nested_structure": False   # 嵌套结构 - 改为False
    }
}

# ---------- 评论身份控制 ----------
COMMENT_IDENTITY_CONTROL = {
    "普通用户": {
        "enabled": True,      # 是否启用此身份
        "percentage": 40,     # 占比百分比
        "count": 6            # 生成数量
    },
    "设计师": {
        "enabled": True,      # 是否启用此身份
        "percentage": 40,     # 占比百分比
        "count": 6            # 生成数量
    },
    "学生/业主": {
        "enabled": True,      # 是否启用此身份
        "percentage": 20,     # 占比百分比
        "count": 3            # 生成数量
    }
}

# ---------- JSON输出模板 ----------
JSON_OUTPUT_TEMPLATE = {
    "grouped_by_identity": {
        "identity": "评论者身份",
        "comments": [
            {
                "content": "评论内容"
            }
        ]
    },
    "flat_structure": {
        "identity": "评论者身份",
        "content": "评论内容"
    }
}


NACOS_CONFIG = {
    "address": "192.168.1.81:8848",
    "namespace": "aiiiin-chord-test",
    "username": "aichord",
    "password": "aichord"
}

SERVER_CONFIG = {
    "project_name": "watercomment",
    "server_name": "aichord-watercomment",
    "server_ip": os.getenv("HOST", "127.0.0.1"),
    "server_port": os.getenv("PORT", "27000"),
    "nacos_group": "BASE",
    "metadata": {"server_name": "aichord-watercomment"}
}

# =========== 新增：视频场景专用提示词 ===========

glm_prompt_video_whole = (
    "视频原始描述：{video_desc}\n"
    "视频中识别出的文字：{ocr_text}\n"
    "请结合以上信息，用专业口吻输出一段总评，不超过150字。"
)

glm_prompt_struct_json = (
    "你是一位爆款抖音，小红书文案助手。\n"
    "请根据以下信息生成纯 JSON，不要 markdown，不要解释。\n\n"
    "输出结构：\n"
    '{"type":"生活化轻夸","comments":['
    '{"identity":"普通用户","content":"<评论1>"},'
    '{"identity":"设计师","content":"<评论2>"},'
    '{"identity":"学生","content":"<评论3>"}'
    "]}\n\n"
    "标题：{title}\n"
    "描述：{desc}"
)