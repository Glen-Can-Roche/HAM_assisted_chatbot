import json
import math
import os
import time
import urllib.error
import urllib.request


OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434").rstrip("/")
LOCAL_LLM_MODEL = os.getenv("LOCAL_LLM_MODEL", "llama3.2:3b")
OLLAMA_EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")
RAG_DOCS_DIR = os.getenv("RAG_DOCS_DIR", "rag_docs")
RAG_INDEX_FILE = os.getenv("RAG_INDEX_FILE", "rag_index.json")
RAG_QA_FILE = os.getenv("RAG_QA_FILE", os.path.join(RAG_DOCS_DIR, "local_qa.md"))

DEFAULT_SOURCES = [
    "README.md",
    "regional_rules.json",
]

MAX_CHUNK_CHARS = 900
TOP_K = 4
MIN_SIMILARITY = 0.24


def is_ollama_available():
    try:
        url = f"{OLLAMA_HOST}/api/tags"
        with urllib.request.urlopen(url, timeout=0.8) as response:
            if response.status == 200:
                return True
    except Exception:
        return False
    return False


def _post_json(path, payload, timeout=30):
    url = f"{OLLAMA_HOST}{path}"
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def _load_text_from_file(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in {".txt", ".md", ".csv", ".yaml", ".yml"}:
        with open(path, "r", encoding="utf-8", errors="ignore") as file:
            return file.read()

    if ext == ".json":
        with open(path, "r", encoding="utf-8", errors="ignore") as file:
            try:
                return json.dumps(json.load(file), indent=2)
            except Exception:
                file.seek(0)
                return file.read()

    if ext == ".pdf":
        try:
            import pypdf
        except Exception:
            return ""

        try:
            reader = pypdf.PdfReader(path)
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        except Exception:
            return ""

    return ""


def _iter_source_files():
    sources = []

    for path in DEFAULT_SOURCES:
        if os.path.isfile(path):
            sources.append(path)

    if os.path.isdir(RAG_DOCS_DIR):
        for root, _, files in os.walk(RAG_DOCS_DIR):
            for name in files:
                if name.startswith("."):
                    continue
                sources.append(os.path.join(root, name))

    return sources


def _chunk_text(text):
    blocks = [block.strip() for block in text.split("\n\n") if block.strip()]
    chunks = []
    current = ""

    for block in blocks:
        if len(current) + len(block) + 2 <= MAX_CHUNK_CHARS:
            current = f"{current}\n\n{block}".strip()
        else:
            if current:
                chunks.append(current)
            current = block

    if current:
        chunks.append(current)

    return chunks


def _embed_text(text):
    payload = {"model": OLLAMA_EMBED_MODEL, "prompt": text}
    response = _post_json("/api/embeddings", payload, timeout=40)
    return response.get("embedding")


def _cosine_similarity(a, b):
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def _load_index():
    if not os.path.exists(RAG_INDEX_FILE):
        return None
    try:
        with open(RAG_INDEX_FILE, "r", encoding="utf-8") as file:
            return json.load(file)
    except Exception:
        return None


def _save_index(index):
    with open(RAG_INDEX_FILE, "w", encoding="utf-8") as file:
        json.dump(index, file)


def _build_index():
    if not is_ollama_available():
        return None

    sources = _iter_source_files()
    if not sources:
        return None

    items = []
    source_meta = {}
    for path in sources:
        try:
            text = _load_text_from_file(path)
        except Exception:
            text = ""
        if not text.strip():
            continue

        chunks = _chunk_text(text)
        for chunk in chunks:
            embedding = _embed_text(chunk)
            if not embedding:
                continue
            items.append(
                {
                    "source": os.path.relpath(path),
                    "text": chunk,
                    "embedding": embedding,
                }
            )

        try:
            source_meta[os.path.relpath(path)] = os.path.getmtime(path)
        except Exception:
            source_meta[os.path.relpath(path)] = time.time()

    if not items:
        return None

    return {
        "embedding_model": OLLAMA_EMBED_MODEL,
        "source_meta": source_meta,
        "items": items,
    }


def _index_is_stale(index):
    if not index:
        return True
    if index.get("embedding_model") != OLLAMA_EMBED_MODEL:
        return True

    source_meta = index.get("source_meta", {})
    for path, mtime in source_meta.items():
        if not os.path.exists(path):
            return True
        try:
            if os.path.getmtime(path) != mtime:
                return True
        except Exception:
            return True

    return False


def ensure_index():
    index = _load_index()
    if not index or _index_is_stale(index):
        index = _build_index()
        if index:
            _save_index(index)
    return index


def retrieve_context(query):
    index = ensure_index()
    if not index:
        return None

    query_embedding = _embed_text(query)
    if not query_embedding:
        return None

    scored = []
    for item in index.get("items", []):
        score = _cosine_similarity(query_embedding, item.get("embedding", []))
        scored.append((score, item))

    scored.sort(key=lambda entry: entry[0], reverse=True)
    top = scored[:TOP_K]
    if not top:
        return None

    top_score = top[0][0]
    context = []
    for score, item in top:
        context.append(
            {
                "score": score,
                "source": item.get("source", "unknown"),
                "text": item.get("text", ""),
            }
        )

    return {"top_score": top_score, "matches": context}


def _build_prompt(query, matches):
    snippets = []
    for match in matches:
        source = match.get("source", "unknown")
        text = match.get("text", "").strip()
        snippets.append(f"Source: {source}\n{text}")

    context = "\n\n".join(snippets)

    return (
        "You are a ham radio assistant. Use only the provided context. "
        "If the context does not answer the question, say you do not have that info locally.\n\n"
        f"Context:\n{context}\n\n"
        f"Question: {query}\n"
        "Answer:" 
    )


def save_qa_to_library(question, answer, path=RAG_QA_FILE):
    question = (question or "").strip()
    answer = (answer or "").strip()
    if not question or not answer:
        return False

    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)

    entry = f"Q: {question}\nA: {answer}\n\n"
    try:
        with open(path, "a", encoding="utf-8") as file:
            file.write(entry)
        return True
    except Exception:
        return False


def generate_local_answer(query):
    try:
        retrieval = retrieve_context(query)
        if not retrieval:
            return None

        top_score = retrieval["top_score"]
        if top_score < MIN_SIMILARITY:
            return {"text": None, "confidence": top_score}

        prompt = _build_prompt(query, retrieval["matches"])
        payload = {
            "model": LOCAL_LLM_MODEL,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.2,
                "num_ctx": 2048,
            },
        }
        response = _post_json("/api/generate", payload, timeout=60)
        text = (response.get("response") or "").strip()
        if not text:
            return {"text": None, "confidence": top_score}
        return {"text": text, "confidence": top_score}
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError):
        return None
    except Exception:
        return None
