from zhipuai import ZhipuAI
import logging

logger = logging.getLogger(__name__)

def ask_glm(api_key: str, user_prompt: str ) -> str:
    try:
        logger.info(f"开始调用 GLM API，API Key 长度: {len(api_key) if api_key else 0}")
        
        client = ZhipuAI(api_key=api_key)
        logger.info("ZhipuAI 客户端创建成功")

        # if media_type not in ["video", "image"]:
        #     raise ValueError("media_type 必须是 'video' 或 'image'")

        # if media_url is None:
        #     raise ValueError("media_url 不能为空")

        logger.info(f"发送请求到 GLM，模型: glm-4.5，prompt 长度: {len(user_prompt)}")
        
        response = client.chat.completions.create(
            model="glm-4.5",
            messages=[
                {"role": "user", "content": user_prompt},

            ],
            thinking={
                "type": "enabled",
            },
            max_tokens=4096,
            temperature=0.6
        )
        
        logger.info(f"GLM API 响应成功，响应对象: {type(response)}")
        
        if not response.choices or len(response.choices) == 0:
            logger.error("GLM 响应中没有 choices")
            return None
            
        content = response.choices[0].message.content
        logger.info(f"GLM 返回内容长度: {len(content) if content else 0}")
        
        return content
        
    except Exception as e:
        logger.error(f"GLM API 调用失败: {str(e)}", exc_info=True)
        raise e