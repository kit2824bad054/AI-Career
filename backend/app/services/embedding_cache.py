"""Thread-safe in-memory and disk embedding cache with SHA-256 content keys."""

from __future__ import annotations

import hashlib
import importlib
import logging
import threading
from pathlib import Path
from typing import Any, Literal

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.core.config import Settings

logger = logging.getLogger(__name__)

_BACKEND_DIR = Path(__file__).resolve().parents[2]
_MODEL_CACHE_LOCK = threading.Lock()
_LOADED_MODELS: dict[str, Any | None] = {}
_CACHE_LOCK = threading.Lock()


def _resolve_cache_dir(raw_dir: str) -> Path:
    path = Path(raw_dir)
    if not path.is_absolute():
        path = _BACKEND_DIR / path
    path.mkdir(parents=True, exist_ok=True)
    return path


def _text_hash(model_key: str, text: str) -> str:
    digest = hashlib.sha256(f"{model_key}::{text.strip()}".encode("utf-8")).hexdigest()
    return digest[:32]


def _load_sentence_transformer(model_name: str) -> Any | None:
    """Lazily load sentence-transformers if installed; memoize result (including miss)."""
    with _MODEL_CACHE_LOCK:
        if model_name in _LOADED_MODELS:
            return _LOADED_MODELS[model_name]
        try:
            st_module = importlib.import_module("sentence_transformers")
            model_cls = getattr(st_module, "SentenceTransformer")
            logger.info("Loading sentence-transformers model '%s'...", model_name)
            model = model_cls(model_name)
            _LOADED_MODELS[model_name] = model
            return model
        except Exception as exc:
            logger.info(
                "sentence-transformers unavailable (%s); falling back to TF-IDF vectors.",
                exc,
            )
            _LOADED_MODELS[model_name] = None
            return None


class EmbeddingCache:
    """Caches normalized vector embeddings and fitted TF-IDF matrices across requests."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._cache_dir = _resolve_cache_dir(settings.embedding_cache_dir)
        self._memory_vectors: dict[str, np.ndarray] = {}
        self._tfidf_cache: dict[str, tuple[TfidfVectorizer, Any]] = {}
        self.hits = 0
        self.misses = 0

    def _active_model(self) -> tuple[Any | None, Literal["sentence-transformers", "tfidf"]]:
        if self._settings.embedding_backend in ("auto", "sentence_transformers"):
            model = _load_sentence_transformer(self._settings.embedding_model_name)
            if model is not None:
                return model, "sentence-transformers"
        return None, "tfidf"

    def encode_texts(
        self,
        texts: list[str],
        *,
        model: Any,
        model_key: str,
    ) -> tuple[np.ndarray, int]:
        """Return L2-normalized dense embeddings, reading/writing memory & disk caches."""
        if not texts:
            return np.empty((0, 0), dtype=np.float32), 0

        vectors: list[np.ndarray | None] = [None] * len(texts)
        missing_indices: list[int] = []
        missing_texts: list[str] = []
        cache_hits_this_call = 0

        with _CACHE_LOCK:
            for idx, text in enumerate(texts):
                key = _text_hash(model_key, text)
                mem_vec = self._memory_vectors.get(key)
                if mem_vec is not None:
                    vectors[idx] = mem_vec
                    cache_hits_this_call += 1
                    continue

                disk_file = self._cache_dir / f"{key}.npy"
                if disk_file.is_file():
                    loaded = np.load(disk_file, allow_pickle=False)
                    self._memory_vectors[key] = loaded
                    vectors[idx] = loaded
                    cache_hits_this_call += 1
                    continue

                missing_indices.append(idx)
                missing_texts.append(text)

        if missing_texts:
            encoded = np.asarray(
                model.encode(missing_texts, normalize_embeddings=True),
                dtype=np.float32,
            )
            with _CACHE_LOCK:
                for local_idx, orig_idx in enumerate(missing_indices):
                    vec = encoded[local_idx]
                    key = _text_hash(model_key, texts[orig_idx])
                    self._memory_vectors[key] = vec
                    disk_file = self._cache_dir / f"{key}.npy"
                    if not disk_file.is_file():
                        np.save(disk_file, vec, allow_pickle=False)
                    vectors[orig_idx] = vec

        self.hits += cache_hits_this_call
        self.misses += len(missing_texts)
        return np.vstack([v for v in vectors if v is not None]), cache_hits_this_call

    def similarity_matrix(
        self,
        query_text: str,
        corpus_texts: list[str],
        *,
        namespace: str,
    ) -> tuple[list[float], Literal["tfidf", "sentence-transformers"], bool]:
        """Compute cosine similarities between `query_text` and `corpus_texts` with caching.

        Returns `(scores, engine_used, cache_hit)` where `cache_hit` is True when the
        career corpus vectors were served entirely from cache.
        """
        if not corpus_texts:
            return [], "tfidf", False
        if not query_text.strip():
            return [0.0] * len(corpus_texts), "tfidf", True

        model, engine = self._active_model()
        if model is not None and engine == "sentence-transformers":
            model_key = f"st:{self._settings.embedding_model_name}:{namespace}"
            corpus_vecs, corpus_hits = self.encode_texts(
                corpus_texts,
                model=model,
                model_key=model_key,
            )
            query_vecs, _ = self.encode_texts(
                [query_text],
                model=model,
                model_key=model_key,
            )
            sims = np.dot(corpus_vecs, query_vecs[0])
            clamped = [float(max(0.0, min(1.0, val))) for val in sims]
            return clamped, "sentence-transformers", corpus_hits == len(corpus_texts)

        # Cached TF-IDF corpus vectorizer + matrix keyed by namespace and corpus hash.
        corpus_key = _text_hash(f"tfidf:{namespace}", "||".join(corpus_texts))
        with _CACHE_LOCK:
            cached = self._tfidf_cache.get(corpus_key)
            if cached is not None:
                vectorizer, corpus_matrix = cached
                self.hits += 1
                corpus_hit = True
            else:
                vectorizer = TfidfVectorizer(
                    ngram_range=(1, 2),
                    stop_words="english",
                    sublinear_tf=True,
                )
                corpus_matrix = vectorizer.fit_transform(corpus_texts)
                self._tfidf_cache[corpus_key] = (vectorizer, corpus_matrix)
                self.misses += 1
                corpus_hit = False

        query_vec = vectorizer.transform([query_text])
        sims = cosine_similarity(query_vec, corpus_matrix).ravel()
        clamped = [float(max(0.0, min(1.0, val))) for val in sims]
        return clamped, "tfidf", corpus_hit


_CACHE_SINGLETONS: dict[tuple[str, str, str], EmbeddingCache] = {}


def get_embedding_cache(settings: Settings) -> EmbeddingCache:
    """Return a shared EmbeddingCache instance scoped to backend/model/cache_dir."""
    cache_key = (
        settings.embedding_backend,
        settings.embedding_model_name,
        settings.embedding_cache_dir,
    )
    with _CACHE_LOCK:
        cache = _CACHE_SINGLETONS.get(cache_key)
        if cache is None:
            cache = EmbeddingCache(settings)
            _CACHE_SINGLETONS[cache_key] = cache
        return cache
