
from pydantic import BaseModel, Field


class DocumentChunkCreateRequest(BaseModel):
    """
    文档分片创建请求模型
    """
    document_id: str
    chunk: str
    metadata: dict = Field(default_factory=dict)

class DocumentChunkCreateResponse(BaseModel):
    """
    文档分片创建响应模型
    """
    document_id: str
    chunk: str
    metadata: dict = Field(default_factory=dict)
   