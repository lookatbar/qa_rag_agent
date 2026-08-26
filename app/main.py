from contextlib import asynccontextmanager

from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI
from app.routers.system import router as system_router
from app.routers.chat import router as chat_router
from app.routers.conversations import router as conversations_router
from app.routers.documents import router as documents_router
from app.routers.knowledge import router as knowledge_router
from app.config.database import Base, engine
from app.models import document, conversations, message  # noqa: F401  确保模型注册到 Base.metadata


# 应用启动：创建数据库表
async def startup():
    Base.metadata.create_all(bind=engine)


# 应用关闭：释放数据库连接池
async def shutdown():
    engine.dispose()


# 定义 lifespan 函数，用于在 FastAPI 应用启动和关闭时执行数据库连接操作
@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时：创建数据库表
    await startup()
    yield
    # 关闭时：释放数据库连接池
    await shutdown()


# 创建 FastAPI 应用实例
app = FastAPI(
    title="RAG智能问题系统", 
    version="1.0.0", 
    lifespan=lifespan
)

# 设置跨域
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(system_router)
app.include_router(knowledge_router)
app.include_router(conversations_router)
app.include_router(documents_router)
app.include_router(chat_router)

#启动服务
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=3001)



