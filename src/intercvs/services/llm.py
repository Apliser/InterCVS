import os
from dotenv import load_dotenv
load_dotenv()
from openai import OpenAI

client = OpenAI(
    api_key=os.environ.get('DEEPSEEK_API_KEY'),
    base_url="https://api.deepseek.com",
)



def build_messages(history: list[dict], character: str) -> list[dict]:
    """把 system prompt 放在最前面，拼上历史对话。"""
    return [{"role": "system", "content": character}, *history]


def chat(history: list[dict], character: str):
    """流式返回：每次 yield 一小段文本，传入完整历史和 system prompt。"""

    stream = client.chat.completions.create(
        model="deepseek-flash",
        messages=build_messages(history, character),
        stream=True,
    )
    for chunk in stream:
        delta = chunk.choices[0].delta
        # 开了 thinking 时，推理阶段的 delta.content 可能是 None，跳过即可
        if delta.content:
            yield delta.content


def summarize(old_summary: str, messages: list[dict]) -> str:
    """把已有摘要和旧对话合并压缩成新的记忆摘要。"""
    dialog = "\n".join(
        f"{'用户' if m['role'] == 'user' else '角色'}：{m['content']}"
        for m in messages
    )
    prompt = f"""你是一个对话记忆整理助手。
已有摘要（可能为空）：
{old_summary or "（无）"}

新增的对话记录：
{dialog}

请把已有摘要和新增对话合并成一段不超过 150 字的中文摘要。
只记录关于用户的重要信息（身份、偏好、经历、人际关系、约定等），
不要记录寒暄，不要编造，直接输出摘要正文。"""

    resp = client.chat.completions.create(
        model="deepseek-flash",
        messages=[{"role": "user", "content": prompt}],
        stream=False,
    )
    return resp.choices[0].message.content.strip()



