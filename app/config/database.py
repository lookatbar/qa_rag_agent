from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base, Session
from app.config import settings

#==============
#初始化数据库
#==============


# 创建数据库模型基类
Base = declarative_base()

# 创建数据库引擎
engine = create_engine(
    settings.db_url, 
    connect_args={"check_same_thread": False}, #多个线程共用同一个 sqlite 连接
    echo=settings.debug
)

# 创建会话工厂
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 定义数据库依赖话管理器
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()