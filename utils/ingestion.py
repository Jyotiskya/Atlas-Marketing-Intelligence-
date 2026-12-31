import os
import pandas as pd
import pdfplumber


def _chunk_text(text, chunk_size=600, chunk_overlap=100):
    """Split text into overlapping chunks while respecting line boundaries where possible."""
    text = text.strip()
    if not text:
        return []
    if len(text) <= chunk_size:
        return [text]

    chunks = []
    start = 0
    length = len(text)
    while start < length:
        end = min(start + chunk_size, length)
        if end < length:
            # Prefer breaking on a newline or space near the end of the window
            newline_pos = text.rfind('\n', start + chunk_size // 2, end)
            if newline_pos != -1:
                end = newline_pos + 1
            else:
                space_pos = text.rfind(' ', start + chunk_size // 2, end)
                if space_pos != -1:
                    end = space_pos + 1
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= length:
            break
        start = max(end - chunk_overlap, start + 1)
    return chunks


def load_strategy_documents(file_path, chunk_size=600, chunk_overlap=100):
    """Extract text from PDF or TXT strategy documents and split into overlapping chunks."""
    if not file_path:
        return []
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Strategy document not found: {file_path}")

    lower = file_path.lower()
    raw_sections = []

    if lower.endswith('.pdf'):
        with pdfplumber.open(file_path) as pdf:
            if len(pdf.pages) == 0:
                raise ValueError("Uploaded PDF file is empty.")
            for page in pdf.pages:
                text = page.extract_text()
                if text and text.strip():
                    raw_sections.append(text.strip())
    elif lower.endswith('.txt'):
        with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
            text = f.read().strip()
            if text:
                raw_sections.append(text)
    else:
        raise ValueError(f"Unsupported document type: {os.path.basename(file_path)}. Upload a PDF or TXT file.")

    if not raw_sections:
        raise ValueError("No readable text could be extracted from the uploaded strategy document.")

    chunks = []
    for section in raw_sections:
        chunks.extend(_chunk_text(section, chunk_size=chunk_size, chunk_overlap=chunk_overlap))
    return chunks
