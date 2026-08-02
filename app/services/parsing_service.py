# =============================================
# 解析服务
# =============================================



def parse_pdf(file_path: str) -> str:
    """
    解析PDF文件
    """
    import fitz
    doc = fitz.open(file_path)
    text_parts = []
    for page in doc:
        text_parts.append(page.get_text())
    doc.close()
    return  "\n".join(text_parts)

def parse_docx(file_path: str) -> str:
    """
    解析Word文件
    """
    import docx
    doc = docx.Document(file_path)
    text_parts = []
    for para in doc.paragraphs:
        text_parts.append(para.text)

    for table in doc.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text for cell in row.cells)
            text_parts.append(row_text)

    return  "\n".join(text_parts)
    
    with open(file_path, "rb") as f:
        content = f.read()
    return content

def parse_doc(file_path: str) -> str:
    """
    解析Word文件
    """
    from docx import Document
    doc = Document(file_path)
    text_parts = []
    for para in doc.paragraphs:
        if para.text.strip():
            text_parts.append(para.text)
    for table in doc.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text for cell in row.cells)
            text_parts.append(row_text)

    return  "\n".join(text_parts)
    
    with open(file_path, "rb") as f:
        content = f.read()
    return content
def parse_excel(file_path: str) -> str:
    """
    解析Excel文件
    """
    from openpyxl import load_workbook
    wb = load_workbook(file_path)
    text_parts = []
    for sheet_name in wb.sheetnames:
        sheet = wb[sheet_name]
        text_parts.append(f"{sheet_name}\n")
        for row in sheet.iter_rows(values_only=True):
            row_text = " | ".join(str(cell) for cell in row if cell is not None)
            if row_text.strip():
                text_parts.append(row_text)
    wb.close()

    return  "\n".join(text_parts)











    df = pd.read_excel(file_path)
    return df.to_string(index=False)

def parse_txt(file_path:str)->str:
    '''
    解析文本文件
    '''
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()
    return content

def parse_pptx(file_path: str) -> str:
    """
    解析PowerPoint文件
    """
    from pptx import Presentation
    prs = Presentation(file_path)
    text_parts = []
    for i,slide in enumerate(prs.slides):
        text_parts.append(f"Slide {i+1}\n")
        for shape in slide.shapes:
            if shape.has_text_frame:
                for para in shape.text_frame.paragraphs:
                    if para.text.strip():
                        text_parts.append(para.text)
    return  "\n".join(text_parts)



    with open(file_path, "rb") as f:
        content = f.read()
    return content

def parse_ppt(file_path: str) -> str:
    """
    解析PowerPoint文件
    """
    from pptx import Presentation
    prs = Presentation(file_path)
    text_parts = []
    for i,slide in enumerate(prs.slides):
        text_parts.append(f"Slide {i+1}\n")
        for shape in slide.shapes:
            if shape.has_text_frame:
                for para in shape.text_frame.paragraphs:
                    if para.text.strip():
                        text_parts.append(para.text)
    return  "\n".join(text_parts)



def parse_md(file_path: str) -> str:
    """
    解析Markdown文件
    """
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()
    return content


PARSER_MAP = {
    "pdf": parse_pdf,
    "docx": parse_docx,
    "doc": parse_doc,
    "xlsx": parse_excel,
    "xls": parse_excel,
    "txt": parse_txt,
    "pptx": parse_pptx,
    "ppt": parse_ppt,
    "md": parse_md,
}


def parse_document(file_path: str, file_type: str) -> str:
    """
    解析文档
    """
    ext = file_type.lower().lstrip(".")
    parser = PARSER_MAP.get(ext, None)
    if not parser:
        raise ValueError(f"不支持的文件类型: {file_type}")
    return parser(file_path)
