import os
import re
import numpy as np
from dotenv import load_dotenv
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

load_dotenv()

NO_INFO_MESSAGE = "This cannot be verified from the uploaded document."

# Lazy-loaded embedding model and cached index state
_embedding_model = None
_embedding_model_failed = False
_cached_chunks_key = None
_cached_backend = None
_cached_index = None
_cached_vectorizer = None
_cached_tfidf_matrix = None

# Heuristic guard for clearly out-of-scope document questions
UNVERIFIABLE_TOPICS = re.compile(
    r"\b(customer lifetime value|clv|ltv|future (sales |revenue )?forecasts?|next month'?s? revenue|"
    r"exact future revenue|individual lead(?:s)? identit(?:y|ies)|lead names?|campaign profitability|"
    r"actual profit|real-world benchmarks?|competitor spend|stock price)\b",
    re.IGNORECASE,
)


def _get_embedding_model():
    """Lazy-load SentenceTransformer model so startup stays fast and resilient."""
    global _embedding_model, _embedding_model_failed
    if os.getenv("DISABLE_TRANSFORMER_EMBEDDINGS", "false").lower() == "true":
        return None
    if _embedding_model is not None:
        return _embedding_model
    if _embedding_model_failed:
        return None
    try:
        from sentence_transformers import SentenceTransformer
        model_name = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
        # Prefer locally cached weights so startup never hangs offline;
        # set ALLOW_MODEL_DOWNLOAD=true in .env to download on first run.
        allow_download = os.getenv("ALLOW_MODEL_DOWNLOAD", "false").lower() == "true"
        _embedding_model = SentenceTransformer(
            model_name,
            local_files_only=not allow_download,
        )
        return _embedding_model
    except Exception:
        _embedding_model_failed = True
        return None


def _build_index(chunks):
    """Build and cache a FAISS cosine-similarity index (with TF-IDF fallback if embeddings unavailable)."""
    global _cached_chunks_key, _cached_backend, _cached_index, _cached_vectorizer, _cached_tfidf_matrix

    chunks_key = tuple(chunks)
    if _cached_chunks_key == chunks_key and _cached_backend is not None:
        return _cached_backend

    model = _get_embedding_model()
    if model is not None:
        try:
            import faiss
            embeddings = model.encode(chunks, convert_to_numpy=True)
            embeddings = np.asarray(embeddings, dtype=np.float32)
            if embeddings.ndim == 1:
                embeddings = embeddings.reshape(1, -1)
            faiss.normalize_L2(embeddings)
            index = faiss.IndexFlatIP(embeddings.shape[1])
            index.add(embeddings)
            _cached_index = index
            _cached_backend = "faiss"
            _cached_chunks_key = chunks_key
            return "faiss"
        except Exception:
            pass

    # Offline / fallback retrieval using TF-IDF cosine similarity
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    tfidf_matrix = vectorizer.fit_transform(chunks)
    _cached_vectorizer = vectorizer
    _cached_tfidf_matrix = tfidf_matrix
    _cached_backend = "tfidf"
    _cached_chunks_key = chunks_key
    return "tfidf"


def retrieve_context(chunks, question, top_k=4, min_score=None):
    """Retrieve the most relevant document chunks for a question using FAISS or TF-IDF fallback."""
    if not chunks or not question or not question.strip():
        return []

    backend = _build_index(chunks)
    top_k = min(top_k, len(chunks))

    if backend == "faiss":
        import faiss
        threshold = 0.25 if min_score is None else min_score
        model = _get_embedding_model()
        query_vec = model.encode([question], convert_to_numpy=True)
        query_vec = np.asarray(query_vec, dtype=np.float32)
        if query_vec.ndim == 1:
            query_vec = query_vec.reshape(1, -1)
        faiss.normalize_L2(query_vec)
        scores, indices = _cached_index.search(query_vec, top_k)
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx != -1 and float(score) >= threshold:
                results.append(chunks[int(idx)])
        return results

    # TF-IDF fallback
    threshold = 0.08 if min_score is None else min_score
    query_vec = _cached_vectorizer.transform([question])
    sims = cosine_similarity(query_vec, _cached_tfidf_matrix).flatten()
    ranked = np.argsort(sims)[::-1][:top_k]
    results = []
    for idx in ranked:
        if float(sims[idx]) >= threshold:
            results.append(chunks[int(idx)])
    return results


def answer_with_deepseek(question, passages):
    """Generate a strictly grounded answer using DeepSeek API (OpenAI-compatible) if configured."""
    api_key = os.getenv("DEEPSEEK_API_KEY", "").strip()
    if not api_key or not passages:
        return None

    base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com").strip()
    model_name = os.getenv("DEEPSEEK_MODEL", "deepseek-chat").strip()
    context_text = "\n\n---\n\n".join(passages)

    system_prompt = (
        "You are Atlas, a careful marketing intelligence assistant for Northstar Systems. "
        "Answer the user's question using ONLY the provided strategy document excerpts. "
        "Do NOT invent numbers, benchmarks, policies, forecasts, customer lifetime value, "
        "or individual lead details. "
        f"If the answer is not explicitly supported by the excerpts, respond exactly with: "
        f"{NO_INFO_MESSAGE}"
    )

    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key, base_url=base_url)
        response = client.chat.completions.create(
            model=model_name,
            temperature=0.0,
            messages=[
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": f"Document excerpts:\n{context_text}\n\nQuestion: {question}",
                },
            ],
        )
        content = response.choices[0].message.content
        return content.strip() if content else None
    except Exception:
        # Fall back to deterministic excerpt-grounded response
        return None


def answer_document_question(question, chunks, top_k=4):
    """Answer a strategy/guideline question grounded in the uploaded document."""
    if not chunks:
        return "Please upload the marketing strategy document (PDF/TXT)."

    if not question or not question.strip():
        return "Please enter a question."

    # Always retrieve relevant passages
    passages = retrieve_context(chunks, question, top_k=top_k)

    # Check if the question asks about explicitly unavailable information
    if UNVERIFIABLE_TOPICS.search(question):
        llm_answer = answer_with_deepseek(question, passages) if passages else None
        if llm_answer:
            return llm_answer
        # Extract the disclaimer section if present in the retrieved document
        for p in passages:
            if "does not provide" in p.lower() or "unavailable" in p.lower():
                return (
                    f"{NO_INFO_MESSAGE}\n\n"
                    f"Relevant note from the uploaded document:\n{p[:600]}"
                )
        return NO_INFO_MESSAGE

    if not passages:
        return NO_INFO_MESSAGE

    # Prefer DeepSeek LLM synthesis when API key is configured
    llm_answer = answer_with_deepseek(question, passages)
    if llm_answer:
        return llm_answer

    # Deterministic document-grounded fallback (no API key configured)
    formatted = "\n\n".join(
        f"{i + 1}. {p}" for i, p in enumerate(passages[:3])
    )
    return f"Based on the uploaded marketing strategy document:\n\n{formatted}"
