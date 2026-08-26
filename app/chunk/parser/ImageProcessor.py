from transformers import pipeline
import easyocr

class ImageProcessor:
    """图片内容提取：OCR + 视觉描述"""
    
    def __init__(self):
        # OCR（支持中英文）
        self.ocr_reader = easyocr.Reader(['ch_sim', 'en'])
        # 图片描述（可选）
        self.captioner = pipeline("image-to-text", 
                                  model="Salesforce/blip-image-captioning-base")
    
    def process(self, image_path: str) -> DocumentElement:
        # 1. OCR提取文字
        ocr_results = self.ocr_reader.readtext(image_path)
        ocr_text = " ".join([res[1] for res in ocr_results])
        
        # 2. 生成描述（用于检索）
        try:
            caption = self.captioner(image_path)[0]['generated_text']
        except:
            caption = "图片"
        
        content = f"[图片描述: {caption}]\n[OCR文字: {ocr_text}]" if ocr_text else f"[图片描述: {caption}]"
        
        return DocumentElement(
            type=ElementType.IMAGE,
            content=content,
            metadata={
                'ocr_text': ocr_text,
                'caption': caption,
                'source_path': image_path
            }
        )