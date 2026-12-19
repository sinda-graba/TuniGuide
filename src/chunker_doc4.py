"""
chunker_doc4.py
---------------
Chunking du document 4 :
"Conseils aux voyageurs – Tunisie"
Ministère de l'Europe et des Affaires étrangères (France), 2026.

Paramètres : chunk_size=800, chunk_overlap=150
Métadonnées : document_id, source, page, author, doc_date, language, title
"""

import sys, json, hashlib
from pathlib import Path
from langchain_text_splitters import RecursiveCharacterTextSplitter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_doc4 import extract_selected_pages, PDF_PATH, SELECTED_PAGES
from cleaner_doc4 import clean_doc4_pages

BASE_DIR    = Path(__file__).resolve().parent.parent
CHUNKS_DIR  = BASE_DIR / "data" / "processed" / "chunks"
CHUNKS_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_PATH = CHUNKS_DIR / "document_4_chunks.json"

CHUNK_SIZE    = 800
CHUNK_OVERLAP = 150

DOC_METADATA = {
    "document_id": "document_4",
    "document_name": "Conseils aux voyageurs – Tunisie",
    "doc_date":  "2026-12-15",
    "author":    "Ministère de l'Europe et des Affaires étrangères (France)",
    "language":  "fr",
    "title":     "Conseils aux voyageurs – Tunisie",
}


def make_chunk_id(source: str, page: int, index: int, text: str) -> str:
    raw = f"{source}|p{page}|i{index}|{text[:80]}"
    return hashlib.md5(raw.encode("utf-8")).hexdigest()


def chunk_pages(cleaned_pages: list[dict]) -> list[dict]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
        length_function=len,
    )
    all_chunks  = []
    chunk_index = 0

    for page in cleaned_pages:
        text        = page["content"]
        meta        = page["metadata"]
        source      = meta["source"]
        page_number = meta["page"]

        if len(text.strip()) < 80:
            continue

        for fragment in splitter.split_text(text):
            if len(fragment.strip()) < 50:
                continue
            chunk_id = make_chunk_id(source, page_number, chunk_index, fragment)
            all_chunks.append({
                "content": fragment,
                "metadata": {
                    **DOC_METADATA,
                    "source":       source,
                    "page":         page_number,
                    "pages":        [page_number],
                    "content_type": "extracted",
                    "chunk_id":     chunk_id,
                    "chunk_index":  chunk_index,
                }
            })
            chunk_index += 1

    return all_chunks


if __name__ == "__main__":
    pages   = extract_selected_pages(PDF_PATH, SELECTED_PAGES)
    cleaned = clean_doc4_pages(pages)
    chunks  = chunk_pages(cleaned)

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(chunks, f, ensure_ascii=False, indent=2)
    print(f"Chunks sauvegardes : {OUTPUT_PATH}")

    sizes = [len(c["content"]) for c in chunks]
    print(f"Nombre total      : {len(chunks)}")
    print(f"Taille min        : {min(sizes)}")
    print(f"Taille max        : {max(sizes)}")
    print(f"Taille moyenne    : {sum(sizes)//len(sizes)}")
    ids = [c["metadata"]["chunk_id"] for c in chunks]
    print(f"Doublons          : {len(ids)-len(set(ids))}")

    from collections import Counter
    for pnum, count in sorted(Counter(c["metadata"]["page"] for c in chunks).items()):
        print(f"  Page {pnum:>2} : {count} chunk(s)")
