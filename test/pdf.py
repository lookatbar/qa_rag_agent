import fitz
doc = fitz.open("D:/project/ai/agents/rag/uploads/AI产品经理需了解的技术知识：语音识别技术.pdf")
text_parts = []
for i,page in enumerate(doc):
    text_parts.append(page.get_text())
    print(f"第{i+1}页内容：{page.get_text()}")
doc.close()