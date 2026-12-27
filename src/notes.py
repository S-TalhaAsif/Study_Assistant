from pathlib import Path
import re
import hashlib
from collections import Counter
from io import BytesIO
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def clean_text(text):
    """Remove standalone page numbers and normalize whitespace."""
    lines = [line.strip() for line in text.splitlines()
             if not re.fullmatch(r"(?:page\s*)?\d+(?:\s*of\s*\d+)?", line.strip(), re.I)]
    return " ".join(" ".join(lines).split())


def chunk_text(text, size=400, overlap=50):
    """Split words into overlapping windows without crossing pages."""
    if not 0 <= overlap < size:
        raise ValueError("Overlap must be smaller than chunk size")
    words = text.split()
    chunks = []
    for start in range(0, len(words), size - overlap):
        chunks.append(" ".join(words[start:start + size]))
        if start + size >= len(words):
            break
    return chunks


def read_pages(data, filename):
    """Read PDF or UTF-8 text bytes into numbered pages."""
    if filename.lower().endswith(".pdf"):
        raw = [p.extract_text() or "" for p in PdfReader(BytesIO(data)).pages]
        # Repeated short edge lines are likely running headers or footers.
        edges = []
        for page in raw:
            lines = [line.strip() for line in page.splitlines() if line.strip()]
            edges.append(set(lines[:2] + lines[-2:]))
        counts = Counter(line for edge in edges for line in edge if len(line) <= 100)
        repeated = {line for line, count in counts.items()
                    if len(raw) >= 3 and count >= max(3, len(raw) * 0.6)}
        pages = []
        for i, page in enumerate(raw):
            lines = page.splitlines()
            edge_indices = [j for j, line in enumerate(lines) if line.strip()]
            edge_indices = set(edge_indices[:2] + edge_indices[-2:])
            body = "\n".join(line for j, line in enumerate(lines)
                              if j not in edge_indices or line.strip() not in repeated)
            pages.append((i + 1, clean_text(body)))
        return pages
    if filename.lower().endswith(".txt"):
        return [(1, clean_text(data.decode("utf-8-sig")))]
    raise ValueError("Only PDF and TXT files are supported")


def collection():
    """Open the persistent local Chroma collection."""
    import chromadb
    from chromadb.utils.embedding_functions.onnx_mini_lm_l6_v2 import ONNXMiniLM_L6_V2
    ONNXMiniLM_L6_V2.DOWNLOAD_PATH = DATA / "models" / "all-MiniLM-L6-v2"
    client = chromadb.PersistentClient(path=str(DATA / "chroma"))
    return client.get_or_create_collection("lecture_notes", metadata={"hnsw:space": "cosine"})


def ingest(data, filename, topic):
    """Replace the indexed chunks for this source file."""
    filename = Path(filename).name
    if not filename or not topic.strip():
        raise ValueError("Filename and topic are required")
    pages = read_pages(data, filename)
    docs, metas, ids = [], [], []
    for page, text in pages:
        for index, chunk in enumerate(chunk_text(text)):
            docs.append(chunk)
            metas.append({"source": filename, "page": page, "topic": topic.strip()})
            ids.append(hashlib.sha256(f"{filename}:{page}:{index}".encode()).hexdigest())
    if not docs:
        raise ValueError("No extractable text found. Scanned PDFs need OCR first.")
    col = collection()
    col.delete(where={"source": filename})
    for start in range(0, len(docs), 100):
        col.upsert(ids=ids[start:start+100], documents=docs[start:start+100],
                   metadatas=metas[start:start+100])
    note_dir = DATA / "notes"
    note_dir.mkdir(parents=True, exist_ok=True)
    (note_dir / filename).write_bytes(data)
    return len(docs)


def search_notes(query, k=4, topic=None, threshold=0.45):
    """Retrieve relevant note chunks and their source, page and cosine distance."""
    col = collection()
    count = col.count()
    if not count or not query.strip():
        return []
    kwargs = {"where": {"topic": topic}} if topic else {}
    result = col.query(query_texts=[query], n_results=min(k, count),
                       include=["documents", "metadatas", "distances"], **kwargs)
    return [{"text": doc, **meta, "distance": distance}
            for doc, meta, distance in zip(result["documents"][0], result["metadatas"][0],
                                           result["distances"][0])
            if distance <= threshold]


def topics():
    col = collection()
    if not col.count():
        return []
    return sorted({m["topic"] for m in col.get(include=["metadatas"])["metadatas"]})


def topic_notes(topic, limit=8):
    """Retrieve a selection of chunks from a topic for quiz generation."""
    result = collection().get(where={"topic": topic}, limit=limit,
                              include=["documents", "metadatas"])
    return [{"text": doc, **meta} for doc, meta in
            zip(result["documents"], result["metadatas"])]
