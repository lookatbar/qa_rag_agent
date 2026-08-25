from transformers import AutoTokenizer, AutoModelForSequenceClassification
import torch
from typing import List, Dict, Optional
from app.chunk.classifier.emuns import ClassificationResult, DocCategory, DocSubCategory

class BERTClassifier:
    """基于轻量BERT的文本分类，需要预训练或微调"""
    
    # 使用轻量模型：如 distilbert-base, bge-small, 或中文 macbert
    MODEL_NAME = "hfl/chinese‑macbert‑base"  # 或 "hfl/chinese-macbert-base"
    
    def __init__(self, model_path: Optional[str] = None):
        self.tokenizer = AutoTokenizer.from_pretrained(model_path or self.MODEL_NAME)
        self.model = AutoModelForSequenceClassification.from_pretrained(
            model_path or self.MODEL_NAME,
            num_labels=len(DocCategory)
        )
        self.id2label = {i: cat for i, cat in enumerate(DocCategory)}
        self.model.eval()
    
    def classify(self, text: str) -> ClassificationResult:
        # 取前512token（DistilBERT限制）
        inputs = self.tokenizer(
            text[:2000],  # 先截断字符，再tokenize
            return_tensors="pt",
            truncation=True,
            max_length=512,
            padding=True
        )
        
        with torch.no_grad():
            outputs = self.model(**inputs)
            probs = torch.softmax(outputs.logits, dim=1)
            confidence, predicted_id = torch.max(probs, dim=1)
        
        pred_id = predicted_id.item()
        conf = confidence.item()
        
        return ClassificationResult(
            category=self.id2label[pred_id],
            sub_category=None,
            confidence=conf,
            method="bert",
            features={'logits': outputs.logits.tolist()},
            reasoning=f"BERT预测类别: {self.id2label[pred_id].value}, 概率: {conf:.3f}",
            suggested_strategy=self._get_strategy(self.id2label[pred_id], None)
        )
    
    def fine_tune(self, train_data: List[tuple], output_dir: str = "./bert_classifier_ft",
                  epochs: int = 3, batch_size: int = 8, learning_rate: float = 2e-5,
                  max_length: int = 512):
        """微调模型
        train_data: [(text, label_id), ...]
        """
        from torch.utils.data import Dataset as TorchDataset
        from transformers import Trainer, TrainingArguments

        class TextDataset(TorchDataset):
            def __init__(self, encodings, labels):
                self.encodings = encodings
                self.labels = labels

            def __len__(self):
                return len(self.labels)

            def __getitem__(self, idx):
                item = {k: v[idx] for k, v in self.encodings.items()}
                item['labels'] = torch.tensor(self.labels[idx])
                return item

        texts = [t[0] for t in train_data]
        labels = [t[1] for t in train_data]

        encodings = self.tokenizer(
            texts, truncation=True, max_length=max_length,
            padding=True, return_tensors='pt'
        )
        dataset = TextDataset(encodings, labels)

        training_args = TrainingArguments(
            output_dir=output_dir,
            num_train_epochs=epochs,
            per_device_train_batch_size=batch_size,
            learning_rate=learning_rate,
            warmup_ratio=0.1,
            weight_decay=0.01,
            logging_steps=10,
            save_strategy='epoch',
            report_to=[]
        )

        trainer = Trainer(
            model=self.model,
            args=training_args,
            train_dataset=dataset
        )
        trainer.train()

        # 保存微调后的模型与tokenizer
        self.model.save_pretrained(output_dir)
        self.tokenizer.save_pretrained(output_dir)
        self.model.eval()

    def _get_strategy(self, category: DocCategory, sub_category: Optional[DocSubCategory]) -> Optional[str]:
        """根据分类结果返回建议策略"""
        strategy_map = {
            DocCategory.CODE: "code_ast",
            DocCategory.TECHNICAL: "semantic_technical",
            DocCategory.POLICY: "hierarchical_policy",
            DocCategory.FAQ: "qa_pair",
            DocCategory.TABULAR: "table_aware",
            DocCategory.LOG: "session_based",
            DocCategory.COMMUNICATION: "thread_aware",
            DocCategory.FINANCIAL: "structured_financial",
            DocCategory.PRODUCT: "semantic_product",
            DocCategory.REPORT: "semantic_report",
            DocCategory.REFERENCE: "semantic",
            DocCategory.UNKNOWN: "default_recursive",
        }
        return strategy_map.get(category, "default_recursive")