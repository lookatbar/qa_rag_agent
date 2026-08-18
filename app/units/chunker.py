from langchain_text_splitters import RecursiveCharacterTextSplitter
from app.config import settings

def create_splitter() -> RecursiveCharacterTextSplitter:
    """创建递归字符分割器实例"""
    return RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        separators=settings.separator
    )

def split_text(text: str) -> list[str]:
    """
    将长文本切分为多个文本块
    :param text: 原始完整文本
    :return: 清洗后的文本分片列表
    """
    raw_text = text.strip()
    if not raw_text:
        return []

    splitter = create_splitter()
    chunks = splitter.split_text(raw_text)

    return [chunk.strip() for chunk in chunks if chunk.strip()]

