from app.chunk.router.splitters.BaseSplitter import BaseSplitter
from langchain_text_splitters import RecursiveCharacterTextSplitter
from typing import List, Dict
from app.chunk.router.enum import ChunkStrategy   
import re


class QASplitter(BaseSplitter):
    """问答对提取分割"""
    
    def split(self, text: str, strategy: ChunkStrategy) -> List[Dict]:
        patterns = strategy.extra_params.get('qa_patterns', ["Q:", "问：", "A:", "答："])
        
        # 通用QA正则
        qa_regex = r'(?:[QqＱ][：:]?\s*|[问疑][：:]?\s*)(.*?)(?=\n\s*(?:[AaＡ][：:]?\s*|[答解][：:]?\s*)|$)'
        answer_regex = r'(?:[AaＡ][：:]?\s*|[答解][：:]?\s*)(.*?)(?=\n\s*(?:[QqＱ][：:]?\s*|[问疑][：:]?\s*)|$)'
        
        questions = re.findall(qa_regex, text, re.DOTALL)
        answers = re.findall(answer_regex, text, re.DOTALL)
        
        chunks = []
        for i, (q, a) in enumerate(zip(questions, answers)):
            q_clean = q.strip()
            a_clean = a.strip()
            if q_clean and a_clean:
                chunks.append({
                    'content': f"问题：{q_clean}\n答案：{a_clean}",
                    'metadata': {
                        'chunk_type': 'qa_pair',
                        'question': q_clean[:200],
                        'pair_index': i
                    }
                })
        
        # 如果没有匹配到QA对，fallback
        if not chunks:
            return RecursiveSplitter().split(text, strategy)
        
        return chunks
