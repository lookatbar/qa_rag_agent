import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from app.config.database import Session, get_db
from app.models.message import Message
from app.models.conversations import Conversation
from app.schemas.common import ApiResponse
from app.schemas.chat import ChatRequest, ChatResponse
from app.config import settings
from app.services.retrieval_service import retrieve_relevant_chunks, build_references
from app.services.llm_service import build_message, llm_chat_stream, llm_chat, get_llm_client

router = APIRouter(prefix="/api/chat", tags=["chat"])


def _maybe_update_title(db: Session, conv: Conversation, message: str) -> None:
    """
    首条用户消息时，用消息内容更新会话标题
    """
    user_msg_count = (
        db.query(Message)
        .filter(Message.conversation_id == conv.id, Message.role == "user")
        .count()
    )
    if user_msg_count == 1 and (
        not conv.title or conv.title in ("新对话", "New conversation")
    ):
        conv.title = message[:50]
        db.commit()


def _build_history(db: Session, conversation_id: str) -> list[dict]:
    """
    组装对话历史
    """
    history_msgs = (
        db.query(Message)
        .filter(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.desc())
        .limit(settings.max_context_messages)
        .all()
    )
    history_msgs.reverse()
    return [{"role": item.role, "content": item.content} for item in history_msgs]


@router.post("")
def chat(body: ChatRequest, db: Session = Depends(get_db)):
    """
    聊天接口
    """
    # 校验会话
    conv = (
        db.query(Conversation)
        .filter(Conversation.id == body.conversation_id)
        .first()
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    # 存用户消息
    user_msg = Message(conversation_id=conv.id, role="user", content=body.message)
    db.add(user_msg)
    db.commit()
    db.refresh(user_msg)

    # 首条用户消息时更新标题
    _maybe_update_title(db, conv, body.message)

    # 召回分片 + 历史
    chunks = retrieve_relevant_chunks(body.message)
    references = build_references(chunks)
    history = _build_history(db, body.conversation_id)

    # 非流式生成
    answer, tokens = llm_chat(
        context_chunks=chunks,
        history=history,
        question=body.message,
        temperature=body.temperature,
    )

    # 存 assistant 消息
    assistant_msg = Message(
        conversation_id=conv.id,
        role="assistant",
        content=answer,
        references=references,
        tokens_used=tokens,
    )
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)

    return ChatResponse(
        answer=answer,
        references=references,
        tokens_used=tokens,
        conversation_id=conv.id,
    ).model_dump()


@router.post("/stream")
def chat_stream(body: ChatRequest, db: Session = Depends(get_db)):
    """
    聊天流接口
    """
    # 判断数据是否存在
    conv = (
        db.query(Conversation).filter(Conversation.id == body.conversation_id).first()
    )
    if not conv:
        return ApiResponse(
            code=1001,
            msg="Conversation not found",
            data={"conversation_id": body.conversation_id},
        ).model_dump()

    # 添加消息
    message = Message(conversation_id=conv.id, role="user", content=body.message)
    db.add(message)
    db.commit()
    db.refresh(message)

    # 更新会话标题
    _maybe_update_title(db, conv, body.message)

    # 添加历史数据
    history = _build_history(db, body.conversation_id)

    # rag 召回分片，并关联参考文件
    chunks = retrieve_relevant_chunks(body.message)
    references = build_references(chunks)

    # 生成流式响应数据
    def generate():
        #
        full_answer = ""
        try:
            for content in llm_chat_stream(
                context_chunks=chunks,
                history=history,
                question=body.message,
                temperature=body.temperature,
            ):
                full_answer += content
                yield f'data:{json.dumps({"type": "chunk", "content": content}, ensure_ascii=False)}\n\n'

            assistant_msg = Message(
                conversation_id=body.conversation_id,
                role="assistant",
                content=full_answer,
                references=references,
                tokens_used=0,
            )
            db.add(assistant_msg)
            db.commit()
            db.refresh(assistant_msg)

            yield f'data:{json.dumps({"type": "done", "references": references, "tokens_used": assistant_msg.tokens_used, "conversation_id": body.conversation_id}, ensure_ascii=False)}\n\n'
        except Exception as e:
            yield f'data:{json.dumps({"type": "error", "msg": str(e)}, ensure_ascii=False)}\n\n'

    # 流式输出
    return StreamingResponse(generate(), media_type="text/event-stream")


@router.post("/suggestions")
def chat_suggestions(body: ChatRequest, db: Session = Depends(get_db)):
    """
    聊天建议接口
    """
    fallback = [
        "可以再详细说明一下吗？",
        "有没有相关的示例？",
        "这个结论的依据是什么？",
    ]

    conv = (
        db.query(Conversation)
        .filter(Conversation.id == body.conversation_id)
        .first()
    )
    if not conv:
        return {"suggestions": fallback}

    history = _build_history(db, body.conversation_id)

    try:
        client = get_llm_client()
        prompt_messages = [
            {
                "role": "system",
                "content": "基于以下对话，生成3个用户可能想继续追问的简短问题，每行一个，不要编号和前缀。",
            }
        ]
        prompt_messages.extend(history)
        prompt_messages.append({"role": "user", "content": body.message})
        response = client.chat.completions.create(
            model=settings.llm_model,
            messages=prompt_messages,
            temperature=0.8,
            max_tokens=200,
        )
        text = response.choices[0].message.content or ""
        suggestions = [
            s.strip().lstrip("0123456789.、-）)） ")
            for s in text.strip().split("\n")
            if s.strip()
        ]
        return {"suggestions": suggestions[:3] if suggestions else fallback}
    except Exception:
        return {"suggestions": fallback}
