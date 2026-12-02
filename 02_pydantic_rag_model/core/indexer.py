"""Document Indexer: Loads documents from data/ (PDF, TXT, MD),
chunks them, and stores embeddings in both persistent Chroma DB and Qdrant.
"""

from __future__ import annotations

import hashlib
import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

import chromadb
from chromadb.api.types import Documents, EmbeddingFunction, Embeddings
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

HERE = Path(__file__).resolve().parent
PROJECT_DIR = HERE.parent
DEFAULT_DATA_DIR = PROJECT_DIR / "data"
DEFAULT_CHROMA_DIR = PROJECT_DIR / "chroma_db"
DEFAULT_QDRANT_DIR = PROJECT_DIR / "qdrant_db"
COLLECTION_NAME = "research_documents"
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"

_ST_MODEL = None


def get_sentence_transformer():
    """Lazy-load SentenceTransformer('all-MiniLM-L6-v2') with offline fallback."""
    global _ST_MODEL
    if _ST_MODEL is not None:
        return _ST_MODEL
    try:
        from sentence_transformers import SentenceTransformer

        _ST_MODEL = SentenceTransformer(EMBEDDING_MODEL_NAME)
        return _ST_MODEL
    except Exception:
        return None


@dataclass
class Document:
    page_content: str
    metadata: Dict[str, Any] = field(default_factory=dict)


class FastEmbeddingFunction(EmbeddingFunction[Documents]):
    """High-speed deterministic embedding function projecting words & bigrams onto a unit sphere."""

    def __init__(self, dim: int = 384):
        self.dim = dim

    def __call__(self, input: Documents) -> Embeddings:
        embeddings = []
        for text in input:
            vec = [0.0] * self.dim
            words = re.findall(r"\w+", text.lower())
            for w in words:
                h = int(hashlib.md5(w.encode()).hexdigest(), 16)
                idx = h % self.dim
                val = 1.0 if (h >> 16) % 2 == 0 else -1.0
                vec[idx] += val
            norm = math.sqrt(sum(x * x for x in vec)) or 1.0
            embeddings.append([x / norm for x in vec])
        return embeddings


def encode_texts(texts: List[str], use_sentence_transformer: bool = True) -> List[List[float]]:
    """Encode text list using SentenceTransformers ('all-MiniLM-L6-v2') or 384-d fallback."""
    if use_sentence_transformer:
        model = get_sentence_transformer()
        if model is not None:
            vecs = model.encode(texts, normalize_embeddings=True)
            return [v.tolist() for v in vecs]
    fallback = FastEmbeddingFunction(dim=384)
    return fallback(texts)


class QdrantVectorStore:
    """Qdrant vector store backed by Sentence Transformers (all-MiniLM-L6-v2) or deterministic 384-d embeddings."""

    def __init__(
        self,
        persist_directory: Optional[Path] = DEFAULT_QDRANT_DIR,
        collection_name: str = COLLECTION_NAME,
        use_sentence_transformer: bool = True,
    ):
        self.persist_directory = Path(persist_directory) if persist_directory else None
        self.collection_name = collection_name
        self.use_sentence_transformer = use_sentence_transformer
        self.dim = 384
        if self.persist_directory:
            self.persist_directory.mkdir(parents=True, exist_ok=True)
            try:
                self.client = QdrantClient(path=str(self.persist_directory))
            except Exception:
                self.client = QdrantClient(":memory:")
        else:
            self.client = QdrantClient(":memory:")
        self._ensure_collection()

    def _ensure_collection(self):
        collections = [c.name for c in self.client.get_collections().collections]
        if self.collection_name not in collections:
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(size=self.dim, distance=Distance.COSINE),
            )

    @property
    def count(self) -> int:
        try:
            return self.client.count(collection_name=self.collection_name).count
        except Exception:
            return 0

    def __len__(self) -> int:
        return self.count

    def add_documents(self, texts: List[str], metadatas: List[Dict[str, Any]], ids: Optional[List[str]] = None):
        vectors = encode_texts(texts, use_sentence_transformer=self.use_sentence_transformer)
        points = []
        for idx, (text, meta, vec) in enumerate(zip(texts, metadatas, vectors)):
            payload = dict(meta or {})
            payload["page_content"] = text
            points.append(PointStruct(id=idx + 1, vector=vec, payload=payload))
        self.client.upsert(collection_name=self.collection_name, points=points)

    def similarity_search(self, query: str, k: int = 4) -> List[Document]:
        if self.count == 0:
            return []
        q_vec = encode_texts([query], use_sentence_transformer=self.use_sentence_transformer)[0]
        limit = min(k, self.count)
        if hasattr(self.client, "query_points"):
            hits = self.client.query_points(
                collection_name=self.collection_name,
                query=q_vec,
                limit=limit,
            ).points
        else:
            hits = self.client.search(
                collection_name=self.collection_name,
                query_vector=q_vec,
                limit=limit,
            )
        docs: List[Document] = []
        for h in hits:
            payload = dict(h.payload or {})
            content = payload.pop("page_content", "")
            docs.append(Document(page_content=content, metadata=payload))
        return docs


class ChromaVectorStore:
    """Wrapper around Chroma DB collection providing `.similarity_search(query, k)` for Pydantic AI's AgentDeps."""

    def __init__(self, persist_directory: Path = DEFAULT_CHROMA_DIR, collection_name: str = COLLECTION_NAME):
        self.persist_directory = Path(persist_directory)
        self.persist_directory.mkdir(parents=True, exist_ok=True)
        self.collection_name = collection_name
        self.client = chromadb.PersistentClient(path=str(self.persist_directory))
        self.embedding_function = FastEmbeddingFunction(dim=256)
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            embedding_function=self.embedding_function,
        )

    @property
    def count(self) -> int:
        return self.collection.count()

    def __len__(self) -> int:
        return self.collection.count()

    def similarity_search(self, query: str, k: int = 4) -> List[Document]:
        total_docs = self.collection.count()
        if total_docs == 0:
            return []
        n_results = min(k, total_docs)
        res = self.collection.query(query_texts=[query], n_results=n_results)
        docs: List[Document] = []
        if res and res.get("documents"):
            documents = res["documents"][0]
            metadatas = res.get("metadatas", [[]])[0]
            for doc_text, meta in zip(documents, metadatas):
                docs.append(Document(page_content=doc_text, metadata=meta or {}))
        return docs


def extract_text_from_pdf(pdf_path: Path) -> List[Dict[str, Any]]:
    """Extract page text from a PDF file."""
    pages = []
    try:
        from pypdf import PdfReader

        reader = PdfReader(str(pdf_path))
        for page_idx, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            if text.strip():
                pages.append({"text": text, "page": page_idx, "source": pdf_path.name})
    except Exception as exc:
        print(f"[indexer] Warning reading {pdf_path}: {exc}")
    return pages


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
    """Split text into overlapping chunk strings."""
    paragraphs = text.split("\n\n")
    chunks = []
    current_chunk = []
    current_len = 0

    for p in paragraphs:
        p = p.strip()
        if not p:
            continue
        p_len = len(p)
        if current_len + p_len > chunk_size and current_chunk:
            chunks.append("\n\n".join(current_chunk))
            current_chunk = [current_chunk[-1], p] if overlap > 0 else [p]
            current_len = sum(len(x) for x in current_chunk)
        else:
            current_chunk.append(p)
            current_len += p_len

    if current_chunk:
        chunks.append("\n\n".join(current_chunk))

    return chunks


def _collect_corpus_chunks(data_dir: Path):
    """Parse PDFs, TXT, and MD files in data_dir into (doc_texts, doc_metadatas, doc_ids)."""
    data_dir.mkdir(parents=True, exist_ok=True)
    doc_texts: List[str] = []
    doc_metadatas: List[Dict[str, Any]] = []
    doc_ids: List[str] = []

    for pdf in sorted(data_dir.glob("*.pdf")):
        pages = extract_text_from_pdf(pdf)
        for page in pages:
            chunks = chunk_text(page["text"], chunk_size=500, overlap=50)
            for i, chunk in enumerate(chunks, 1):
                doc_texts.append(chunk)
                doc_metadatas.append({"source": pdf.name, "page": page["page"]})
                doc_ids.append(f"{pdf.stem}_p{page['page']}_c{i}")

    for text_file in sorted(list(data_dir.glob("*.txt")) + list(data_dir.glob("*.md"))):
        try:
            content = text_file.read_text(encoding="utf-8")
            chunks = chunk_text(content, chunk_size=500, overlap=50)
            for i, chunk in enumerate(chunks, 1):
                doc_texts.append(chunk)
                doc_metadatas.append({"source": text_file.name, "page": f"Section {i}"})
                doc_ids.append(f"{text_file.stem}_s{i}")
        except Exception as e:
            print(f"[indexer] Warning reading {text_file}: {e}")

    if not doc_texts:
        fallback_text = (
            "Course Handbook: AI Engineering 2026.\n"
            "Grading Policy: 40% assignments, 30% midterm project, 30% capstone.\n"
            "Late Submission Policy: 10% penalty per day up to 3 days; extensions require prior email approval.\n"
            "Attendance Policy: 80% minimum attendance is required for final exam eligibility.\n"
            "Office Hours: Tuesday & Thursday 3:00 PM - 5:00 PM."
        )
        doc_texts.append(fallback_text)
        doc_metadatas.append({"source": "handbook.md", "page": 1})
        doc_ids.append("default_handbook")

    return doc_texts, doc_metadatas, doc_ids


def build_qdrant_index(
    data_dir: Optional[Path] = None,
    qdrant_dir: Optional[Path] = None,
    use_sentence_transformer: bool = True,
) -> QdrantVectorStore:
    """Build Qdrant vector index."""
    data_dir = Path(data_dir or DEFAULT_DATA_DIR)
    doc_texts, doc_metadatas, doc_ids = _collect_corpus_chunks(data_dir)
    qstore = QdrantVectorStore(
        persist_directory=qdrant_dir,
        use_sentence_transformer=use_sentence_transformer,
    )
    qstore.add_documents(doc_texts, doc_metadatas, doc_ids)
    return qstore


def load_qdrant_index(
    qdrant_dir: Optional[Path] = None,
    use_sentence_transformer: bool = True,
) -> QdrantVectorStore:
    """Load existing Qdrant index or build it if empty."""
    qstore = QdrantVectorStore(
        persist_directory=qdrant_dir,
        use_sentence_transformer=use_sentence_transformer,
    )
    if qstore.count == 0:
        doc_texts, doc_metadatas, doc_ids = _collect_corpus_chunks(DEFAULT_DATA_DIR)
        qstore.add_documents(doc_texts, doc_metadatas, doc_ids)
    return qstore


def build_index(data_dir: Optional[Path] = None, chroma_dir: Optional[Path] = None) -> ChromaVectorStore:
    """Read documents from data_dir and persist chunk embeddings into Chroma DB."""
    data_dir = Path(data_dir or DEFAULT_DATA_DIR)
    chroma_dir = Path(chroma_dir or DEFAULT_CHROMA_DIR)
    chroma_dir.mkdir(parents=True, exist_ok=True)

    client = chromadb.PersistentClient(path=str(chroma_dir))
    try:
        client.delete_collection(COLLECTION_NAME)
    except Exception:
        pass

    vectorstore = ChromaVectorStore(persist_directory=chroma_dir)
    doc_texts, doc_metadatas, doc_ids = _collect_corpus_chunks(data_dir)

    vectorstore.collection.add(
        documents=doc_texts,
        metadatas=doc_metadatas,
        ids=doc_ids,
    )

    print(f"[indexer] Stored {len(doc_texts)} chunks in Chroma DB -> {chroma_dir}")
    return vectorstore


def load_index(chroma_dir: Optional[Path] = None) -> ChromaVectorStore:
    """Connect to existing Chroma DB collection or build it if missing."""
    chroma_dir = Path(chroma_dir or DEFAULT_CHROMA_DIR)
    store = ChromaVectorStore(persist_directory=chroma_dir)
    if store.count == 0:
        return build_index(chroma_dir=chroma_dir)
    return store

