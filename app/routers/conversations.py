from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func

from app.config.database import Session, get_db
from app.models.conversations import Conversation
from app.models.message import Message
from app.schemas.conversation import ConversationCreateRequest, ConversationUpdateRequest

router = APIRouter(prefix="/api/conversations", tags=["conversations"])


@router.get("")
def conversations_list(db: Session = Depends(get_db)):
    """
    获取会话列表接口
    """
    convs = (
        db.query(Conversation).order_by(Conversation.updated_at.desc()).all()
    )
    # 批量统计每个会话的消息数，避免 N+1 查询
    counts = dict(
        db.query(Message.conversation_id, func.count(Message.id))
        .group_by(Message.conversation_id)
        .all()
    )
    return [
        {**c.to_dict(), "message_count": counts.get(c.id, 0)}
        for c in convs
    ]


@router.post("")
def conversations_create(body: ConversationCreateRequest, db: Session = Depends(get_db)):
    """
    创建会话接口
    """
    conv = Conversation(
        title=body.title,
        document_ids=body.document_ids or [],
    )
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return conv.to_dict()


@router.get("/{id}")
def conversations_detail(id: str, db: Session = Depends(get_db)):
    """
    会话详情接口
    """
    conv = db.query(Conversation).filter(Conversation.id == id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conv.to_dict()


@router.put("/{id}")
def conversations_update(id: str, body: ConversationUpdateRequest, db: Session = Depends(get_db)):
    """
    更新会话接口
    """
    conv = db.query(Conversation).filter(Conversation.id == id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    if body.title is not None:
        conv.title = body.title
    if body.document_ids is not None:
        conv.document_ids = body.document_ids

    db.commit()
    db.refresh(conv)
    return conv.to_dict()


@router.delete("/{id}")
def conversations_delete(id: str, db: Session = Depends(get_db)):
    """
    删除会话接口
    """
    conv = db.query(Conversation).filter(Conversation.id == id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    # 先删除关联消息，再删除会话
    db.query(Message).filter(Message.conversation_id == id).delete()
    db.delete(conv)
    db.commit()
    return {"success": True, "id": id}


@router.get("/{id}/messages")
def conversations_messages(id: str, db: Session = Depends(get_db)):
    """
    获取会话消息接口
    """
    conv = db.query(Conversation).filter(Conversation.id == id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    messages = (
        db.query(Message)
        .filter(Message.conversation_id == id)
        .order_by(Message.created_at.asc())
        .all()
    )
    return [m.to_dict() for m in messages]
