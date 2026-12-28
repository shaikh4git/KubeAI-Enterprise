# This file is part of the backend services for generating embeddings using the Sentence Transformers library.
# sentence-transformers is a Python framework that provides pre-trained models for generating embeddings for sentences, paragraphs, 
#  and documents. It is built on top of the Hugging Face Transformers library and provides an easy-to-use interface for generating embeddings.
 

from sentence_transformers import SentenceTransformer


MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

_model = None


def get_embedding_model():
    global _model

    if _model is None:
        _model = SentenceTransformer(
            MODEL_NAME,
            device="cpu",
        )

    return _model


def generate_embeddings(texts: list[str]) -> list[list[float]]:
    model = get_embedding_model()

    embeddings = model.encode(
        texts,
        normalize_embeddings=True,
        show_progress_bar=False,
    )

    return embeddings.tolist()