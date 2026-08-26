from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "RAG智能问题系统"
    debug: bool = True

    # 关系型数据库配置
    db_url: str = "sqlite:///./chroma_db/rag.db"  
    db_user: str = ""
    db_password: str = ""

    #Chroma 向量数据库配置
    chroma_db_path: str = "./resources/chroma_db"
    chroma_db_name: str = "qa_rag_documents"

    # Embedding model
    embedding_model_name: str = "BAAI/bge-small-zh-v1.5"
    embedding_dim: int = 512

    # 大模型
    llm_model: str = "qwen-max"
    llm_base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    llm_api_key: str = ""
    llm_max_tokens: int = 2048
    llm_temperature: float = 0.7

   
   # 分片配置
    chunk_size: int = 500
    chunk_overlap: int = 50
    separator: list[str] = ["\n\n", "\n", "。", "！", "？", "；", ".", "!", "?", ";", " ",""]
    chunk_bert_model_path: str = "./resources/models/chinese-macbert-base"
    chunk_l2_threshold: float = 0.75
    chunk_l3_threshold: float = 0.70
    chunk_review_threshold: float = 0.6

   # Retrieval 召回配置
    retrieval_top_k: int = 5
    retrieval_similarity_threshold: float = 0.5

    # 文件上传
    upload_dir: str = "./uploads"
    upload_max_files: int = 100
    upload_max_size: int = 1024 * 1024 * 50 # 10MB

    # 上下文配置
    max_context_messages: int = 10

    #本地配置文件,仅本地使用，生产上不 忽略：
    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "allow", # {忽略：ignore，允许：allow}
        }
        
settings = Settings()