
import os
os.environ["MODELSCOPE_HUB_ENDPOINT"] = "https://modelscope.cn/api/v1"

from modelscope import AutoModel, AutoTokenizer, snapshot_download

# 目标保存目录，r"" 原始字符串，避免Windows转义
local_model_dir = r"D:\project\ai\agents\qa_agent\qa_rag_agent\resources\models\chinese-macbert-base"

# 1.下载模型到指定文件夹
model_dir = snapshot_download(
    model_id="hfl/chinese-macbert-base",
    local_dir=local_model_dir,      # ✅直接保存到此目录
    #local_dir_use_symlinks=False    # Windows一定要关闭符号链接
)

# 2.从本地文件夹加载，不再联网下载
tokenizer = AutoTokenizer.from_pretrained(model_dir)
model = AutoModel.from_pretrained(model_dir)

