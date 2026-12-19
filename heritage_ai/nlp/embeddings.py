"""CPU semantic embeddings from a provisioned directory; bounded in-memory cache."""
from collections import OrderedDict
from threading import Lock

import numpy as np

from heritage_ai.common.config import model_path


class LocalEmbeddings:
    def __init__(self):
        self.model = None
        self.path = None
        self.cache = OrderedDict()
        self.lock = Lock()

    def encode(self, texts: list[str]) -> np.ndarray | None:
        path = model_path("HERITAGE_EMBEDDING_MODEL_PATH")
        if path is None:
            return None  # Explicit lexical fallback, never described as semantic embeddings.
        if not path.is_dir():
            raise RuntimeError("Local embedding model directory does not exist.")
        with self.lock:
            if self.model is None or path != self.path:
                try:
                    from sentence_transformers import SentenceTransformer
                    self.model = SentenceTransformer(str(path), device="cpu",
                                                     local_files_only=True,
                                                     trust_remote_code=False)
                except Exception:
                    raise RuntimeError("Cannot load local embeddings. Install .[semantic] and "
                                       "configure a multilingual model directory.") from None
                self.path = path
                self.cache.clear()
            missing = list(dict.fromkeys(t for t in texts if t not in self.cache))
            if missing:
                try:
                    vectors = self.model.encode(missing, normalize_embeddings=True,
                                                convert_to_numpy=True, show_progress_bar=False)
                except Exception:
                    raise RuntimeError("Local embedding inference failed.") from None
                for text, vector in zip(missing, vectors, strict=True):
                    self.cache[text] = vector
            result = np.asarray([self.cache[t] for t in texts])
            for text in texts:
                self.cache.move_to_end(text)
            while len(self.cache) > 512:
                self.cache.popitem(last=False)
            return result


embeddings = LocalEmbeddings()
