# =============================
# 向量模型服务
# =============================

from __future__ import annotations

import hashlib
from pathlib import Path

from chromadb import Collection, PersistentClient
from chromadb.config import Settings as ChromaSettings
from sentence_transformers import SentenceTransformer

from app.config import settings


_embedding_client: PersistentClient | None = None
_embedding_model: SentenceTransformer | None = None


def query_chunks(query: str, top_k: int | None = None) -> list[dict]:
    """
    查询与查询相关的分片
    """

    # 查询分片
    if top_k is None:
        top_k = settings.retrieval_top_k
    collection = get_collection()
    query_embedding = embed_query(query)
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        include=["documents", "metadatas", "distances"],
    )

    chunks = []
    if results and results["ids"] and results["ids"][0]:
        for i, chunk_id in enumerate(results["ids"][0]):
            distance = results["distances"][0][i] if results["distances"] else 1.0
            similarity = 1.0 - distance

            chunk = {
                "id": chunk_id,
                "content": results["documents"][0][i],
                "similarity": round(similarity, 4),
                "metadata": results["metadatas"][0][i],
            }
            chunks.append(chunk)

    return chunks


def get_knowledge_stats() -> dict:
    """
    获取知识库统计信息
    """
    collection = get_collection()
    count = collection.count()
    return {
        "total_chunks": count,
        "collection_name": settings.chroma_db_name,
    }


def get_embedding_client() -> PersistentClient:
    """
    获取向量模型客户端
    """
    global _embedding_client
    if _embedding_client is None:
        # 获取向量模型客户端路径
        Path(settings.chroma_db_path).mkdir(parents=True, exist_ok=True)
        _embedding_client = PersistentClient(
            path=settings.chroma_db_path,
            settings=ChromaSettings(
                anonymized_telemetry=False
            ),  # 关闭 Chroma 官方匿名遥测上报
        )
    return _embedding_client


def get_collection() -> Collection:
    """
    获取向量模型集合
    """
    client = get_embedding_client()
    collection = client.get_or_create_collection(
        name=settings.chroma_db_name,
        metadata={"hnsw:space": "cosine"},  # 余弦相似度空间
    )
    return collection


def get_embedding_model() -> SentenceTransformer:
    """
    获取向量模型
    """
    global _embedding_model
    if _embedding_model is None:
        _embedding_model = SentenceTransformer(
            settings.embedding_model_name
        )  # 自动下载模型
    return _embedding_model


def embed_text(texts: list[str]) -> list[list[float]]:
    """
    对文本进行向量化
    """
    model = get_embedding_model()
    embeddings = model.encode(texts, normalize_embeddings=True)
    return embeddings.tolist()


def embed_query(text: str) -> list[float]:
    """
    对查询进行向量化
    """
    model = get_embedding_model()
    embedding = model.encode(text, normalize_embeddings=True)
    return embedding.tolist()


def compute_file_hash(file_path: str) -> str:
    """
    计算文件哈希值
    """
    hasher = hashlib.md5()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def add_chunks_to_collection(
    chunks: list[str], document_id: str, file_name: str, file_path: str
) -> int:
    """
    将分片添加到向量模型集合
    """
    if not chunks:
        return 0
    collection = get_collection()
    embeddings = embed_text(chunks)
    file_hash = compute_file_hash(file_path)
    total_chunks = len(chunks)

    ids = [f"chunk_{document_id}_{i}" for i in range(total_chunks)]
    metadatas = [
        {
            "source": file_path,
            "chunk_index": i,
            "total_chunks": total_chunks,
            "file_hash": file_hash,
            "document_id": document_id,
            "file_name": file_name,
        }
        for i in range(total_chunks)
    ]

    # 存储到向量数据库
    collection.add(
        documents=chunks,
        embeddings=embeddings,
        ids=ids,
        metadatas=metadatas,
    )
    return total_chunks


def delete_chunks_by_document(document_id: str) -> int:
    """
    从向量模型集合中删除分片
    """
    collection = get_collection()
    before = collection.count()
    collection.delete(where={"document_id": document_id})
    after = collection.count()
    return before - after
