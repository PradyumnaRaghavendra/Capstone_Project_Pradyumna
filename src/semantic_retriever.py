"""Semantic retrieval using embeddings."""

try:
    from sentence_transformers import SentenceTransformer
    HAS_EMBEDDINGS = True
except ImportError:
    HAS_EMBEDDINGS = False


class SemanticRetriever:
    """Retrieve passages using semantic similarity."""

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        if not HAS_EMBEDDINGS:
            raise RuntimeError("sentence-transformers not installed. Run: pip install sentence-transformers")
        self.model = SentenceTransformer(model_name)
        self.passages = []
        self.embeddings = None

    def index_passages(self, passages: list[dict]) -> None:
        """Index passages for retrieval."""
        self.passages = passages
        texts = [p.get("text", "") for p in passages]
        self.embeddings = self.model.encode(texts, convert_to_tensor=False)

    def retrieve(self, query: str, top_k: int = 5) -> list[dict]:
        """Retrieve top-k most relevant passages."""
        if self.embeddings is None:
            return self.passages[:top_k]

        query_embedding = self.model.encode(query, convert_to_tensor=False)

        # Compute cosine similarity
        import numpy as np
        similarities = np.dot(self.embeddings, query_embedding) / (
            np.linalg.norm(self.embeddings, axis=1) * np.linalg.norm(query_embedding)
        )

        # Get top-k indices
        top_indices = np.argsort(similarities)[::-1][:top_k]

        return [self.passages[i] for i in top_indices]
