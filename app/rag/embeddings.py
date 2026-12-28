from pathlib import Path

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from app.config import MODEL_DIR


class MiniLM:
    """Sentence Transformers all-MiniLM-L6-v2, ONNX + masked mean pooling."""

    version = "minilm-1110a243-mean-256"

    def __init__(self, folder: Path = MODEL_DIR):
        self.tokenizer = Tokenizer.from_file(str(folder / "tokenizer.json"))
        if hasattr(self.tokenizer, "compile"):
            from tokenizers import Padding, Truncation

            self.tokenizer.padding = Padding()
            self.tokenizer.truncation = Truncation(max_length=256)
            self.tokenizer = self.tokenizer.compile()
        else:
            self.tokenizer.enable_padding()
            self.tokenizer.enable_truncation(max_length=256)
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 4
        self.model = ort.InferenceSession(
            str(folder / "model.onnx"), opts, providers=["CPUExecutionProvider"]
        )

    def encode(self, texts: list[str]) -> np.ndarray:
        vectors = []
        for start in range(0, len(texts), 24):
            batch = self.tokenizer.encode_batch(texts[start : start + 24])
            feed = {
                key: np.asarray([getattr(row, attr) for row in batch], dtype=np.int64)
                for key, attr in (
                    ("input_ids", "ids"),
                    ("attention_mask", "attention_mask"),
                    ("token_type_ids", "type_ids"),
                )
            }
            hidden = self.model.run(None, feed)[0]
            mask = feed["attention_mask"][:, :, None].astype("float32")
            vec = (hidden * mask).sum(axis=1) / mask.sum(axis=1)
            vectors.append(
                vec / np.maximum(np.linalg.norm(vec, axis=1, keepdims=True), 1e-9)
            )
        return np.ascontiguousarray(np.vstack(vectors), dtype="float32")
