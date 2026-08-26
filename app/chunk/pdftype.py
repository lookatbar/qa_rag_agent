import os
import csv
import fitz

class PdfType(IntEnum):
    """
    PDF类型
    """

    SCANNED = (1, "scanned【纯扫描无OCR】")
    OCR_SCANNED = (2, "ocr_scanned【扫描+OCR】")
    TEXT = (3, "text【原生文本PDF】")
    MIXED = (4, "mixed【混合PDF】")

    def __new__(cls, value: int, desc: str):
        obj = int.__new__(cls, value)
        obj._value_ = value
        obj.desc = desc
        return obj


def get_pdf_type(pdf_path, text_threshold=50, img_threshold=2):
    doc = fitz.open(pdf_path)
    page_cnt = len(doc)
    text_pages = 0
    scan_pages = 0
    ocr_scan_pages = 0

    for page_idx in range(page_cnt):
        page = doc[page_idx]
        text = page.get_text().strip()
        text_len = len(text)
        img_list = page.get_images(full=True)
        img_count = len(img_list)

        if text_len >= text_threshold:
            if img_count >= img_threshold:
                ocr_scan_pages += 1
            else:
                text_pages += 1
        else:
            scan_pages += 1
    doc.close()

    # 判定整体类型
    if scan_pages == page_cnt:
        pdf_type = PdfType.SCANNED
    elif ocr_scan_pages == page_cnt and text_pages == 0:
        pdf_type = PdfType.OCR_SCANNED
    elif text_pages == page_cnt:
        pdf_type = PdfType.TEXT
    else:
        pdf_type = PdfType.MIXED

    return {
        "filename": os.path.basename(pdf_path),
        "total_page": page_cnt,
        "text_pages": text_pages,
        "scan_pages": scan_pages,
        "ocr_scan_pages": ocr_scan_pages,
        "pdf_type": pdf_type
    }

