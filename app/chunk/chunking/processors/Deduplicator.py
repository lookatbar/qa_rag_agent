class Deduplicator(BasePostprocessor):
    """去重"""
    def process(self, chunks: List[Chunk], strategy: 'ChunkStrategy') -> List[Chunk]:
        seen = set()
        result = []
        for chunk in chunks:
            key = hashlib.md5(chunk.content[:200].encode()).hexdigest()
            if key not in seen:
                seen.add(key)
                result.append(chunk)
            else:
                chunk.metadata["duplicate_removed"] = True
        return result