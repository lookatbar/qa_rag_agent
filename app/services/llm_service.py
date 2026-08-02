from typing import List

import httpx

from app.config import settings
from openai import OpenAI


# ======================================
# LLM服务
# ======================================

_client: OpenAI | None = None


def get_llm_client():
    global _client
    if _client is None:
        # 显式传入 http_client 以绕过 openai 1.51.0 + httpx 0.28.1
        # 版本冲突导致的 'proxies' 关键字参数错误
        http_client = httpx.Client(timeout=httpx.Timeout(300.0))
        _client = OpenAI(
            api_key=settings.llm_api_key,
            base_url=settings.llm_base_url,
            http_client=http_client,
        )
    return _client


SYSTEM_PROMPT = """你是一个智能文档问答助手。请根据提供的参考文档，回答用户的问题。

指南：
根据提供的上下文回答。如果上下文中不包含答案，请说“提供的文档未包含足够信息来回答此问题”。
在引用来源的句子末尾标注来源，如[1]、[2]等。
回答要简洁清晰。列举项目时使用项目符号。
如果问题是后续追问，请考虑对话历史。
使用与用户相同的语言回答。
"""


def llm_chat_stream(
    context_chunks: list[dict],
    history: list[dict],
    question: str,
    temperature: float | None = None,
) -> List[str]:
    """
    聊天流式接口
    """
    # 创建大模型client
    client = get_llm_client()

    # 生成新的提示词
    messagelist = build_message(context_chunks, history, question)

    # 获取大模型响应
    response = client.chat.completions.create(
        model=settings.llm_model,
        messages=messagelist,
        temperature=(
            temperature if temperature is not None else settings.llm_temperature
        ),
        max_tokens=settings.llm_max_tokens,
        stream=True,
    )

    # 处理流式响应
    for chunk in response:
        if chunk.choices and chunk.choices[0].delta.content:
            yield chunk.choices[0].delta.content
    return []

def llm_chat(
    context_chunks: list[dict],
    history: list[dict],
    question: str,
    temperature: float | None = None,
) -> tuple[str, int]:
    """
    聊天接口
    """
    # 创建大模型client
    client = get_llm_client()

    # 生成新的提示词
    messagelist = build_message(context_chunks, history, question)

    # 获取大模型响应
    response = client.chat.completions.create(
        model=settings.llm_model,
        messages=messagelist,
        temperature=(
            temperature if temperature is not None else settings.llm_temperature
        ),
        max_tokens=settings.llm_max_tokens,
    )

    # 处理响应
    answer = response.choices[0].message.content or ""
    tokens = response.usage.total_tokens if response.usage else 0
    return answer,tokens


def build_message(
    context_chunks: list[dict], history: list[dict], question: str
) -> list[dict]:
    """
    构建消息列表
    """
    #组装上下文提示词
    context_text = "\n\n===\n\n".join(
        [
            f"[Source{i+1}]({chunk.get('metadata', '').get('file_name', 'unknown')})\n {chunk['content']}"
            for i, chunk in enumerate(context_chunks)
        ]
    )

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
    ]

    if context_text:
        messages.append(
            {
                "role": "system",
                "content": f"Reference document context:\n\n{context_text}",
            }
        )
    
    #组装历史提示词
    for item in history:
        messages.append({"role": item["role"], "content": item["content"]})

    #组装用户提示词
    messages.append({"role": "user", "content": question})

    return messages
