"""
chunker_doc3.py
---------------
Découpage en chunks du document 3.

Document : Catalogue Nature – Discover Tunisia
Source   : ONTT / Discover Tunisia
Langue   : Français
Année    : 2016

Paramètres :
  chunk_size    : 800
  chunk_overlap : 150

Le document est du texte narratif continu (descriptions de parcs,
régions, espèces animales). Pas de tableaux statistiques — pas de
table_formatter nécessaire.

Pages intégrées : 23 pages touristiques (3, 6, 8, 10, 12, 14, 17-33)
                 + page 34 (informations générales Tunisie)
Total : 24 pages.

Métadonnées de chaque chunk :
  document_id, source, page, pages, content_type,
  chunk_id, chunk_index, doc_date, author, language
"""

import sys
import json
import hashlib
from pathlib import Path

from langchain_text_splitters import RecursiveCharacterTextSplitter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_doc3 import extract_selected_pages, PDF_PATH, SELECTED_PAGES
from cleaner_doc3 import clean_doc3_pages

# ── Chemins ───────────────────────────────────────────────────────────────────
BASE_DIR    = Path(__file__).resolve().parent.parent
CHUNKS_DIR  = BASE_DIR / "data" / "processed" / "chunks"
CHUNKS_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_PATH = CHUNKS_DIR / "document_3_chunks.json"

# ── Paramètres ────────────────────────────────────────────────────────────────
CHUNK_SIZE    = 800
CHUNK_OVERLAP = 150

# ── Métadonnées fixes ─────────────────────────────────────────────────────────
DOC_METADATA = {
    "document_id":   "document_3",
    "document_name": "Catalogue Nature – Discover Tunisia",
    "doc_date":      "2016",
    "author":        "Office National du Tourisme Tunisien (ONTT)",
    "language":      "fr",
}


def make_chunk_id(source: str, page: int, index: int, text: str) -> str:
    """Identifiant unique basé sur un hash MD5 du contenu."""
    raw = f"{source}|p{page}|i{index}|{text[:80]}"
    return hashlib.md5(raw.encode("utf-8")).hexdigest()


def chunk_pages(cleaned_pages: list[dict]) -> list[dict]:
    """
    Découpe chaque page nettoyée en chunks.
    Les pages trop courtes (< 100 car.) sont ignorées.
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size      = CHUNK_SIZE,
        chunk_overlap   = CHUNK_OVERLAP,
        separators      = ["\n\n", "\n", ". ", " ", ""],
        length_function = len,
    )

    all_chunks  = []
    chunk_index = 0

    for page in cleaned_pages:
        text        = page["content"]
        meta        = page["metadata"]
        source      = meta["source"]
        page_number = meta["page"]

        # Ignorer les pages avec trop peu de contenu après nettoyage
        if len(text.strip()) < 100:
            continue

        fragments = splitter.split_text(text)

        for fragment in fragments:
            if len(fragment.strip()) < 50:
                continue  # Ignorer les fragments trop courts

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


def save_chunks(chunks: list[dict], output_path: Path) -> None:
    """Sauvegarde les chunks en JSON."""
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(chunks, f, ensure_ascii=False, indent=2)
    print(f"Chunks sauvegardes : {output_path}")


# ── Vérification ──────────────────────────────────────────────────────────────
if __name__ == "__main__":

    # Extraire les 23 pages touristiques + page 34
    pages_main = extract_selected_pages(PDF_PATH, SELECTED_PAGES)
    pages_p34  = extract_selected_pages(PDF_PATH, [34])
    all_pages  = pages_main + pages_p34

    # Nettoyage
    cleaned_pages = clean_doc3_pages(all_pages)

    # Chunking
    chunks = chunk_pages(cleaned_pages)

    # Sauvegarde
    save_chunks(chunks, OUTPUT_PATH)

    # ── Bilan ─────────────────────────────────────────────────────────────
    sizes = [len(c["content"]) for c in chunks]

    print(f"\n=== Bilan du chunking — Document 3 ===")
    print(f"  Pages traitées         : {len(SELECTED_PAGES) + 1} (23 + page 34)")
    print(f"  Nombre total de chunks : {len(chunks)}")
    print(f"  Taille min             : {min(sizes)} caractères")
    print(f"  Taille max             : {max(sizes)} caractères")
    print(f"  Taille moyenne         : {sum(sizes) // len(sizes)} caractères")

    print(f"\n  Distribution :")
    print(f"    < 200 caractères  : {sum(1 for s in sizes if s < 200)}")
    print(f"    200–400           : {sum(1 for s in sizes if 200 <= s < 400)}")
    print(f"    400–600           : {sum(1 for s in sizes if 400 <= s < 600)}")
    print(f"    600–800           : {sum(1 for s in sizes if 600 <= s < 800)}")
    print(f"    > 800 caractères  : {sum(1 for s in sizes if s > 800)}")

    ids = [c["metadata"]["chunk_id"] for c in chunks]
    if len(ids) == len(set(ids)):
        print(f"\n  Aucun chunk dupliqué.")
    else:
        print(f"\n  ATTENTION : {len(ids) - len(set(ids))} chunk(s) dupliqué(s).")

    # ── Répartition par page ───────────────────────────────────────────────
    print(f"\n  Chunks par page :")
    from collections import Counter
    page_counts = Counter(c["metadata"]["page"] for c in chunks)
    for page_num in sorted(page_counts):
        print(f"    Page {page_num:>2} : {page_counts[page_num]} chunk(s)")

    # ── Aperçu des 3 premiers chunks ──────────────────────────────────────
    print(f"\n=== Aperçu des 3 premiers chunks ===\n")
    for i, chunk in enumerate(chunks[:3]):
        meta = chunk["metadata"]
        print(f"  --- Chunk {i} ---")
        print(f"  Page    : {meta['page']}")
        print(f"  Taille  : {len(chunk['content'])} caractères")
        print(f"  ID      : {meta['chunk_id']}")
        print(f"  Contenu :\n{chunk['content'][:400]}")
        print()
