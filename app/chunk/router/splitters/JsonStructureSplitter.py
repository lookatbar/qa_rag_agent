from app.chunk.router.splitters.BaseSplitter import BaseSplitter
from typing import List, Dict
from app.chunk.router.enum import ChunkStrategy   
from langchain_text_splitters import RecursiveCharacterTextSplitter
from typing import Any

class JsonStructureSplitter(BaseSplitter):
    """JSON结构分割"""
    
    def split(self, text: str, strategy: ChunkStrategy) -> List[Dict]:
        import json
        
        try:
            data = json.loads(text)
        except:
            return RecursiveSplitter().split(text, strategy)
        
        chunks = []
        self._traverse_json(data, "", chunks, strategy)
        return chunks
    
    def _traverse_json(self, obj: Any, path: str, chunks: List[Dict], 
                       strategy: ChunkStrategy):
        """递归遍历JSON结构"""
        if isinstance(obj, dict):
            for key, value in obj.items():
                current_path = f"{path}.{key}" if path else key
                
                if isinstance(value, (str, int, float, bool)):
                    content = f"{current_path}: {value}"
                    if len(content) > strategy.min_chunk_length:
                        chunks.append({
                            'content': content,
                            'metadata': {
                                'chunk_type': 'json_leaf',
                                'json_path': current_path,
                                'key': key
                            }
                        })
                elif isinstance(value, (dict, list)):
                    self._traverse_json(value, current_path, chunks, strategy)
        
        elif isinstance(obj, list):
            for i, item in enumerate(obj):
                current_path = f"{path}[{i}]"
                if isinstance(item, (str, int, float, bool)):
                    content = f"{current_path}: {item}"
                    if len(content) > strategy.min_chunk_length:
                        chunks.append({
                            'content': content,
                            'metadata': {
                                'chunk_type': 'json_leaf',
                                'json_path': current_path,
                                'index': i
                            }
                        })
                elif isinstance(item, (dict, list)):
                    self._traverse_json(item, current_path, chunks, strategy)