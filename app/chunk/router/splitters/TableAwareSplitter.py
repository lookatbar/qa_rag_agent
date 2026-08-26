from app.chunk.router.splitters.BaseSplitter import BaseSplitter
from langchain_text_splitters import RecursiveCharacterTextSplitter
from typing import List, Dict
from app.chunk.router.enum import ChunkStrategy   
import pandas as pd
from io import StringIO


class TableAwareSplitter(BaseSplitter):
    """表格感知分割"""
    
    def split(self, text: str, strategy: ChunkStrategy) -> List[Dict]:
        # 尝试解析CSV格式
        try:
            df = pd.read_csv(StringIO(text))
            return self._split_dataframe(df, strategy)
        except:
            pass
        
        # 尝试Markdown表格
        if '|' in text:
            return self._split_markdown_table(text, strategy)
        
        # Fallback
        return RecursiveSplitter().split(text, strategy)
    
    def _split_dataframe(self, df: pd.DataFrame, strategy: ChunkStrategy) -> List[Dict]:
        rows_per_chunk = strategy.extra_params.get('rows_per_chunk', 20)
        preserve_headers = strategy.extra_params.get('preserve_headers', True)
        headers = df.columns.tolist()
        header_str = " | ".join(str(h) for h in headers)
        
        chunks = []
        for i in range(0, len(df), rows_per_chunk):
            chunk_df = df.iloc[i:i+rows_per_chunk]
            rows_text = chunk_df.to_string(index=False, header=not preserve_headers)
            
            content = f"表头：{header_str}\n{rows_text}" if preserve_headers else rows_text
            
            chunks.append({
                'content': content,
                'metadata': {
                    'chunk_type': 'table_segment',
                    'row_start': i,
                    'row_end': min(i + rows_per_chunk, len(df)),
                    'headers': headers,
                    'total_rows': len(df)
                }
            })
        return chunks
    
    def _split_markdown_table(self, text: str, strategy: ChunkStrategy) -> List[Dict]:
        # 简单实现：按行数分割
        lines = text.split('\n')
        rows_per_chunk = strategy.extra_params.get('rows_per_chunk', 20)
        
        # 找到表头行和分隔行
        header_lines = []
        data_lines = []
        for i, line in enumerate(lines):
            if '|' in line:
                if i == 0 or (i == 1 and '---' in line):
                    header_lines.append(line)
                else:
                    data_lines.append(line)
        
        chunks = []
        for i in range(0, len(data_lines), rows_per_chunk):
            chunk_lines = header_lines + data_lines[i:i+rows_per_chunk]
            chunks.append({
                'content': '\n'.join(chunk_lines),
                'metadata': {
                    'chunk_type': 'markdown_table',
                    'row_start': i
                }
            })
        return chunks
