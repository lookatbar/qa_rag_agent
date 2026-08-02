from fastapi import APIRouter, Depends

from app.config.database import Session, get_db
from app.models.document import Document
from app.schemas.chat import KnowledgeSearchRequest
from app.services.embedding_service import get_knowledge_stats
from app.services.retrieval_service import retrieve_relevant_chunks

router = APIRouter(prefix="/api/knowledge", tags=["knowledge"])


@router.get("/stats")
def knowledge_stats(db: Session = Depends(get_db)):
    """
    获取知识库统计信息接口
    """
    # 向量库分片统计
    stats = get_knowledge_stats()

    # 关系库文档统计
    total_documents = db.query(Document).count()
    completed = db.query(Document).filter(Document.status == "completed").count()
    processing = db.query(Document).filter(
        Document.status.in_(["pending", "processing"])
    ).count()
    failed = db.query(Document).filter(Document.status == "failed").count()

    return {
        "total_chunks": stats.get("total_chunks", 0),
        "total_documents": total_documents,
        "completed": completed,
        "processing": processing,
        "failed": failed,
        "collection_name": stats.get("collection_name", ""),
    }


@router.post("/search")
def knowledge_search(body: KnowledgeSearchRequest, db: Session = Depends(get_db)):
    """
    检索测试
    """
    chunks = retrieve_relevant_chunks(body.query, body.top_k)
    return chunks
