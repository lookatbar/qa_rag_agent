from pydantic import BaseModel, Field
from typing import Optional, List


class ChatRequest(BaseModel):
    """
    聊天请求模型
    """

    conversation_id: str
    message: str
    temperature: Optional[float] = None


class ReferenceOut(BaseModel):
    """
    参考文档模型
    """

    index: int
    source_file: str
    chunk_index: int
    content: str
    similarity: float


class ChatResponse(BaseModel):
    """
    聊天响应模型
    """

    answer: str
    references: list[ReferenceOut] = []
    tokens_used: int = 0
    conversation_id: str


class KnowledgeSearchRequest(BaseModel):
    """
    知识库搜索请求模型
    """

    query: str
    top_k: Optional[int] = None
