from app.chunk.parser.DocumentParserFactory import DocumentParserFactory
from app.chunk.classifier.AdaptiveDocumentClassifier import AdaptiveDocumentClassifier
from app.config import settings
from app.chunk import chunk_file
import json
from dataclasses import asdict
from app.chunk.router.StrategyRegistry import StrategyRegistry
from app.chunk.router.StrategyRouter import StrategyRouter
from app.chunk.router.ChunkingPipeline import ChunkingPipeline

# factory = DocumentParserFactory()
# docs = factory.parse(r"D:\project\ai\agents\rags\RAG-Multi-Corpus\datasets\Velvera Technologies\docx\accessories.docx")



# classifier = AdaptiveDocumentClassifier(
#     llm_api_key=settings.llm_api_key,
#     llm_api_base_url=settings.llm_base_url,
#     bert_model_path=r"D:\project\ai\agents\qa_agent\qa_rag_agent\resources\models\chinese-macbert-base",
#     l2_threshold = 0.75,   # L2置信度阈值
#     l3_threshold = 0.70  # L3置信度阈值
# )
#results = classifier.classify(r"D:\project\ai\agents\qa_agent\qa_rag_agent\uploads\ai产品经理面试高频100题.pdf")

chunks = chunk_file(r"D:\project\ai\agents\rags\RAG-Multi-Corpus\datasets\Velvera Technologies\docx\accessories.docx")
print(chunks)
