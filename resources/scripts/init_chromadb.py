import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

#1。创建客户端
# PersistentClient 本地文件方式，HttpClient 远程方式
client = chromadb.PersistentClient(path="./chroma_db")

# 2.创建向量模型
embeddings = SentenceTransformerEmbeddingFunction(
    model_name="BAAI/bge-small-zh-v1.5",# BAAI/bge-m3 模型会更好，但是更吃内存，需要远程部署
    device="cpu",  # 有显卡改为 "cuda"
    normalize_embeddings=True, # True 向量归一化,BGE 系列模型推荐开启归一化，余弦相似度计算效果更好
)

# 3.创建collection
collection = client.get_or_create_collection(
    name="qa_rag_documents",
    embedding_function=embeddings,
)

# 4.添加文档



