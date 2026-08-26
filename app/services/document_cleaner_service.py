import json
import re
import logging
from pathlib import Path
import fitz  # pymupdf
from docx import Document
from openpyxl import load_workbook
from pptx import Presentation

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 加载配置
with open("doc_clean_config.json", "r", encoding="utf-8") as f:
    CONFIG = json.load(f)


def remove_control_chars(text: str) -> str:
    """移除不可见控制字符"""
    return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text)


def full_half_width_normalize(text: str) -> str:
    """全角半角空格归一化，保留标点数字"""
    text = text.replace("\u3000", " ")
    return text


def compress_newlines(text: str, max_nl: int = 2) -> str:
    """压缩连续换行"""
    pattern = r"\n\s*\n+"
    replace = "\n" * max_nl
    return re.sub(pattern, replace, text)


def general_clean(raw_text: str) -> str:
    """全局清洗入口"""
    g_cfg = CONFIG["general"]
    t = raw_text
    if g_cfg["remove_invisible_char"]:
        t = remove_control_chars(t)
    if g_cfg["strip_full_half_space"]:
        t = full_half_width_normalize(t)
    if g_cfg["compress_newline"]:
        t = compress_newlines(t, max_nl=g_cfg["max_continuous_newline"])
    return t.strip()


def read_file_with_encoding_fallback(filepath: Path, encodings):
    for enc in encodings:
        try:
            with open(filepath, "r", encoding=enc) as f:
                return f.read()
        except Exception:
            continue
    raise Exception("编码全部解析失败")


def process_txt(filepath: Path):
    cfg = CONFIG["txt"]
    raw = read_file_with_encoding_fallback(filepath, cfg["encoding_fallback"])
    text = general_clean(raw)
    return {
        "file_name": filepath.name,
        "file_type": "txt",
        "content": text,
        "meta": {"source": str(filepath)}
    }


def process_docx(filepath: Path):
    cfg = CONFIG["docx"]
    doc = Document(filepath)
    parts = []
    for para in doc.paragraphs:
        txt = para.text.strip()
        if txt:
            parts.append(txt)
    # 简单表格转markdown
    for tbl in doc.tables:
        md_rows = []
        for row in tbl.rows:
            cells = [c.text.strip() for c in row.cells]
            md_rows.append("| " + " | ".join(cells) + " |")
        if md_rows:
            parts.append("\n".join(md_rows))
    raw_text = "\n".join(parts)
    clean_text = general_clean(raw_text)
    return {
        "file_name": filepath.name,
        "file_type": "docx",
        "content": clean_text,
        "meta": {"source": str(filepath)}
    }


def check_pdf_has_text(filepath: Path) -> bool:
    doc = fitz.open(filepath)
    for page in doc[:3]:
        t = page.get_text()
        if len(t.strip()) > 30:
            return True
    return False


def process_pdf_text(filepath: Path):
    cfg = CONFIG["pdf_text"]
    doc = fitz.open(filepath)
    page_texts = []
    for page in doc:
        txt = page.get_text()
        # 简单处理换行断词  word‑break → wordbreak
        if cfg["fix_word_hyphen"]:
            txt = re.sub(r"(\w+)\-\n(\w+)", r"\1\2", txt)
        page_texts.append(txt)
    raw_text = "\n\n".join(page_texts)
    clean_text = general_clean(raw_text)
    return {
        "file_name": filepath.name,
        "file_type": "pdf_text",
        "content": clean_text,
        "meta": {"source": str(filepath)}
    }


def process_xlsx(filepath: Path):
    cfg = CONFIG["xlsx"]
    wb = load_workbook(filepath, read_only=True, data_only=True)
    output = []
    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        rows_md = []
        for row in ws.iter_rows(values_only=True):
            row_cells = [str(c) if c is not None else "" for c in row]
            rows_md.append("| " + " | ".join(row_cells) + " |")
        if rows_md:
            output.append(f"## Sheet:{sheet_name}\n" + "\n".join(rows_md))
    raw_text = "\n\n".join(output)
    clean_text = general_clean(raw_text)
    return {
        "file_name": filepath.name,
        "file_type": "xlsx",
        "content": clean_text,
        "meta": {"source": str(filepath)}
    }


def process_pptx(filepath: Path):
    cfg = CONFIG["pptx"]
    prs = Presentation(filepath)
    slide_list = []
    for idx, slide in enumerate(prs.slides):
        slide_text = []
        for shape in slide.shapes:
            if hasattr(shape, "text") and shape.text.strip():
                slide_text.append(shape.text.strip())
        body = "\n".join(slide_text)
        slide_list.append(f"--- Slide {idx+1} ---\n{body}")
    raw_text = "\n\n".join(slide_list)
    clean_text = general_clean(raw_text)
    return {
        "file_name": filepath.name,
        "file_type": "pptx",
        "content": clean_text,
        "meta": {"source": str(filepath)}
    }


def dispatch(file_path: Path):
    suffix = file_path.suffix.lower()
    if suffix == ".txt":
        return process_txt(file_path)
    elif suffix == ".docx":
        return process_docx(file_path)
    elif suffix == ".pdf":
        has_text = check_pdf_has_text(file_path)
        if has_text:
            return process_pdf_text(file_path)
        else:
            return {"status": "skip", "msg": "扫描PDF，本demo暂未实现OCR", "file_name": file_path.name}
    elif suffix == ".xlsx":
        return process_xlsx(file_path)
    elif suffix == ".pptx":
        return process_pptx(file_path)
    else:
        return {"status": "skip", "msg": "不支持格式", "file_name": file_path.name}


def batch_clean(folder: Path, out_jsonl: str = "clean_output.jsonl"):
    results = []
    for f in folder.rglob("*"):
        if f.is_file():
            logger.info(f"处理文件：{f.name}")
            res = dispatch(f)
            results.append(res)
    # 输出jsonl
    with open(out_jsonl, "w", encoding="utf-8") as fw:
        for item in results:
            fw.write(json.dumps(item, ensure_ascii=False) + "\n")
    logger.info(f"处理完成，输出：{out_jsonl}")
    return results


if __name__ == "__main__":
    # 修改为你的文档目录
    DOC_FOLDER = Path("./uploads")
    batch_clean(DOC_FOLDER)