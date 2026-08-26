import os

from fastapi import APIRouter, Depends, UploadFile, File, BackgroundTasks, HTTPException

from app.config.database import Session, get_db
from app.config import settings
from app.models.document import Document
from app.schemas.common import ApiResponse
from app.units.enums import DocumentStatus
from app.services.document_service import save_upload_file, process_document_async
from app.services.embedding_service import delete_chunks_by_document


router = APIRouter(prefix="/api/documents", tags=["documents"])


@router.post("/upload")
def documents_upload(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    background_tasks: BackgroundTasks = None,
):
    """
    上传文档接口
    """
    #根据后缀名过滤文件
    ext = os.path.splitext(file.filename or "")[1].lower().lstrip(".")
    if ext not in ["pdf", "docx", "doc", "xlsx", "xls", "pptx", "txt", "md"]:
        raise HTTPException(status_code=400, detail=f"Unsupported file format: {ext}")

    #过滤文件大小
    content = file.file.read()
    if len(content) > settings.upload_max_size:
        raise HTTPException(
            status_code=400,
            detail=f"File size exceeds {settings.upload_max_size} bytes",
        )

    #保存文件到本地
    file_path, stored_name = save_upload_file(content, file.filename or "unknown")

    # 保存到关系数据库
    doc = Document(
        name=file.filename or "unknown",
        file_path=file_path,
        file_type=ext,
        file_size=len(content),
        status=DocumentStatus.PENDIN.value,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    # 异步：文档向量化处理
    background_tasks.add_task(process_document_async, doc.id)
    return ApiResponse(data={"document_id": doc.id, "status": doc.status}).model_dump()


@router.get("")
def documents_list(db: Session = Depends(get_db)):
    """
    获取文档列表接口
    """
    docs = db.query(Document).order_by(Document.created_at.desc()).all()
    return [d.to_dict() for d in docs]


@router.get("/{id}")
def documents_detail(id: str, db: Session = Depends(get_db)):
    """
    文档详情接口
    """
    doc = db.query(Document).filter(Document.id == id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc.to_dict()


@router.delete("/{id}")
def documents_delete(id: str, db: Session = Depends(get_db)):
    """
    删除文档接口
    """
    doc = db.query(Document).filter(Document.id == id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    # 清理向量库中该文档的分片（失败不阻断删除）
    try:
        delete_chunks_by_document(id)
    except Exception:
        pass

    db.delete(doc)
    db.commit()
    return {"success": True, "id": id}
