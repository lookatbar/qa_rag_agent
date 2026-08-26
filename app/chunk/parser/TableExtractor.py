import camelot  # 或 tabula-py

class TableExtractor:
    """PDF表格专用提取"""
    
    def extract_tables(self, pdf_path: str, page_num: int = None) -> List[DocumentElement]:
        tables = []
        
        # Camelot: lattice模式（有框线表格）+ stream模式（无框线表格）
        try:
            # 有框线表格
            lattice_tables = camelot.read_pdf(
                pdf_path, 
                pages=str(page_num) if page_num else 'all',
                flavor='lattice'
            )
            for table in lattice_tables:
                tables.append(self._camelot_to_element(table, 'lattice'))
        except Exception as e:
            pass
        
        try:
            # 无框线表格
            stream_tables = camelot.read_pdf(
                pdf_path,
                pages=str(page_num) if page_num else 'all', 
                flavor='stream'
            )
            for table in stream_tables:
                tables.append(self._camelot_to_element(table, 'stream'))
        except Exception as e:
            pass
        
        return tables
    
    def _camelot_to_element(self, table, flavor: str) -> DocumentElement:
        df = table.df
        data = df.values.tolist()
        return DocumentElement(
            type=ElementType.TABLE,
            content=df.to_string(),
            metadata={
                'table_data': data,
                'headers': data[0] if data else [],
                'extraction_method': flavor,
                'accuracy': table.accuracy if hasattr(table, 'accuracy') else None
            }
        )