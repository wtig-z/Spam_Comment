from openai import OpenAI

def ask_deepseek(api_key: str, model: str, user_prompt: str) -> str:
    client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "你是一个有帮助的助手"},
            {"role": "user", "content": user_prompt}
        ]
    )
    return response.choices[0].message.content
