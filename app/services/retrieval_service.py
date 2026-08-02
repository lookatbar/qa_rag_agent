from app.config import settings
from app.services.embedding_service import query_chunks

# =============================
# Rag召回服务
# =============================


def retrieve_relevant_chunks(query: str, top_k: int | None = None) -> list[dict]:
    """
    召回与查询相关的分片
    """
    # 查询分片
    if top_k is None:
        top_k = settings.retrieval_top_k
    results = query_chunks(query, top_k=top_k * 2)

    # 相似度过滤
    filtered = [
        r
        for r in results
        if r.get("similarity", 0) > settings.retrieval_similarity_threshold
    ]

    # 分片去重
    seen = set()  # 用于存储已见的分片内容哈希值
    deduped = []
    for item in filtered:
        key = item.get("content"[:100])
        if key not in seen:
            seen.add(key)
            deduped.append(item)

    return deduped[:top_k]


def format_context(chunks: list[dict]) -> str:
    """
    格式化上下文内容
    """
    parts = []
    for i, chunk in enumerate(chunks):
        source = chunk.get("metadata", {}).get("file_name", "unknown")
        parts.append(f"[Source{i+1}]({source})\n{chunk['content']}")

    return "\n\n---\n\n".join(parts)


def build_references(chunks: list[dict]) -> list[dict]:
    """
    构建参考文件
    """
    return [
        {
            "index": i + 1,
            "source_file": chunk.get("metadata", {}).get("file_name", ""),
            "chunk_index": chunk.get("metadata", {}).get("chunk_index", 0),
            "content": chunk["content"][:300],
            "similarity": chunk.get("similarity", 0),
        }
        for i, chunk in enumerate(chunks)
    ]
