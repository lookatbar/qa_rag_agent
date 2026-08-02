from sqlalchemy.orm import Session

from app.models import Document
from app.config.database import SessionLocal
from app.units.enums import DocumentStatus, ErrCode
from app.units.chunker import split_text
from app.services.parsing_service import parse_document
from app.services.embedding_service import delete_chunks_by_document, add_chunks_to_collection

import os
from datetime import datetime, timezone
from app.config.config import settings


# ==============================================
# 文档服务
# ==============================================


def process_document(db: Session, document_id: str) -> None:
    """
    处理文档向量化
    """
    # 查询文档
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        return

    try:
        #更新处理状态
        document.status = DocumentStatus.PROCESSING.value
        db.commit()

        # 解析文档内容
        text = parse_document(document.file_path,document.file_type)
        chunks = split_text(text)
        chunk_count = add_chunks_to_collection(
            chunks=chunks,
            document_id=document.id,
            file_name=document.name,
            file_path=document.file_path
        )
        document.status = DocumentStatus.COMPLETED.value
        document.chunk_count = chunk_count
        document.updated_at = datetime.now(timezone.utc)
        db.commit()

    except Exception as e:
        document.status = DocumentStatus.FAILED.value
        document.updated_at = datetime.now(timezone.utc)
        db.commit()
        raise e


def process_document_async(document_id: str) -> None:
    """
    异步处理文档向量化
    """
    db = SessionLocal()
    try:
        process_document(db, document_id)
    finally:
        db.close()


def reprocess_document(db: Session, document_id: str) -> None:
    # 重新处理文档内容
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise ValueError("Document not found")

    # 删除文档的所有分块
    delete_chunks_by_document(document_id)

    # 整理文档
    process_document(db, document_id)


def save_upload_file(content: bytes, file_name: str) -> tuple[str, str]:
    """
    保存上传的文件
    """
    # 保存文件到指定路径
    os.makedirs("uploads", exist_ok=True)
    filepath = f"uploads/{file_name}"
    with open(filepath, "wb") as f:
        f.write(content)
    return filepath, file_name
