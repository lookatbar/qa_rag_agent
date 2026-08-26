from pydantic import BaseModel
from pydantic_settings import BaseSettings


class GeneralConfig(BaseModel):
    remove_invisible_char: bool = True
    compress_newline: bool = True
    max_continuous_newline: int = 2
    min_chunk_text_len: int = 8
    keep_number_and_symbol: bool = True
    strip_full_half_space: bool = True


class TxtConfig(BaseModel):
    auto_fix_encoding: bool = True
    encoding_fallback: list[str] = ["utf-8", "gbk", "gb2312"]
    merge_paragraph_inner_break: bool = True
    drop_all_blank_line: bool = False


class DocxConfig(BaseModel):
    remove_header_footer: bool = True
    remove_page_number: bool = True
    remove_comment: bool = True
    remove_revision_track: bool = True
    convert_table_to_markdown: bool = True
    drop_textbox_watermark: bool = True


class PdfTextConfig(BaseModel):
    remove_header_footer: bool = True
    remove_page_num: bool = True
    remove_footnote_copyright: bool = True
    fix_column_layout: bool = True
    fix_word_hyphen: bool = True
    merge_cross_page_paragraph: bool = True
    convert_table_to_markdown: bool = True


class PdfScanConfig(BaseModel):
    ocr_engine: str = "paddleocr"
    ocr_correct_char: bool = True
    remove_ocr_noise_symbol: bool = True
    rearrange_layout: bool = True


class XlsxConfig(BaseModel):
    skip_empty_sheet: bool = True
    fill_merge_cell: bool = True
    drop_empty_row_col: bool = True
    drop_subtotal_row: bool = True
    drop_comment: bool = True
    output_format: str = "markdown"


class PptxConfig(BaseModel):
    remove_master_footer: bool = True
    remove_slide_page_num: bool = True
    drop_speaker_note: bool = True
    merge_fragment_textbox: bool = True
    skip_empty_slide: bool = True
    convert_table_to_markdown: bool = True


class FileParseSettings(BaseSettings):
    """文档解析全局配置，继承 BaseSettings，支持从环境变量 / json 文件加载"""
    general: GeneralConfig
    txt: TxtConfig
    docx: DocxConfig
    pdf_text: PdfTextConfig
    pdf_scan: PdfScanConfig
    xlsx: XlsxConfig
    pptx: PptxConfig

    model_config = SettingsConfigDict(
        env_nested_delimiter="__",
        json_file="doc_clear_config.json",
        json_file_encoding="utf-8"
    )