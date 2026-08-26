from typing import List, Optional

from pydantic import BaseModel


class ConversationCreateRequest(BaseModel):
    """
    创建会话请求模型
    """

    title: str
    document_ids: Optional[List[str]] = []


class ConversationUpdateRequest(BaseModel):
    """
    更新会话请求模型
    """

    title: Optional[str] = None
    document_ids: Optional[List[str]] = None
