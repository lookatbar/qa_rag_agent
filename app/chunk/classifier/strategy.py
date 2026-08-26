from app.chunk.classifier.emuns import DocCategory

STRATEGY_MAPPING = {
    # 类别 → 分片策略配置
    DocCategory.CODE: {
        'splitter': 'code_splitter',
        'chunk_size': 1500,
        'language': 'auto_detect',
        'preserve_indent': True
    },
    DocCategory.TECHNICAL: {
        'splitter': 'markdown_header',
        'chunk_size': 1000,
        'hierarchy': True
    },
    DocCategory.POLICY: {
        'splitter': 'hierarchical',
        'parent_size': 3000,
        'child_size': 400,
        'by_chapter': True
    },
    DocCategory.FAQ: {
        'splitter': 'qa_extractor',
        'chunk_size': 500,
        'overlap': 0
    },
    DocCategory.TABULAR: {
        'splitter': 'table_aware',
        'rows_per_chunk': 20,
        'preserve_headers': True
    },
    DocCategory.LOG: {
        'splitter': 'regex',
        'pattern': r'\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}',
        'chunk_size': 2000
    },
    DocCategory.COMMUNICATION: {
        'splitter': 'thread_aware',
        'chunk_size': 800,
        'include_metadata': True
    },
    DocCategory.UNKNOWN: {
        'splitter': 'recursive',
        'chunk_size': 512,
        'overlap': 100
    }
}