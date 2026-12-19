"""
chunker_doc2.py
---------------
Découpage en chunks du document 2.

Amélioration v2 :
  Le texte brut des tableaux est maintenant converti en phrases
  narratives par table_formatter.py avant le chunking.
  Chaque chunk est ainsi auto-suffisant et lisible par le LLM
  sans ambiguïté sur les colonnes.

  Exemple de transformation :
    AVANT : DJERBA-ZARZIS\n5,4\n6,1\n6,5\n0,4
    APRÈS : DJERBA-ZARZIS : 2021 = 5,4 nuitées, 2022 = 6,1 nuitées,
            2023 = 6,5 nuitées (écart = 0,4 jour).

Paramètres :
  chunk_size    : 800 (texte narratif, plus compact que le brut)
  chunk_overlap : 150
"""

import sys
import json
import hashlib
from pathlib import Path

from langchain_text_splitters import RecursiveCharacterTextSplitter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_doc2 import extract_selected_pages, PDF_PATH, SELECTED_PAGES
from cleaner_doc2 import clean_doc2_pages
from table_formatter import format_table

# ── Chemins ───────────────────────────────────────────────────────────────────
BASE_DIR    = Path(__file__).resolve().parent.parent
CHUNKS_DIR  = BASE_DIR / "data" / "processed" / "chunks"
CHUNKS_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_PATH = CHUNKS_DIR / "document_2_chunks.json"

# ── Paramètres ────────────────────────────────────────────────────────────────
CHUNK_SIZE    = 800
CHUNK_OVERLAP = 150

# ── Métadonnées fixes ─────────────────────────────────────────────────────────
DOC_METADATA = {
    "document_id": "document_2",
    "doc_date":    "2023",
    "author":      "Office National du Tourisme Tunisien (ONTT)",
    "language":    "fr",
}


def make_chunk_id(source: str, page: int, index: int, text: str) -> str:
    """Identifiant unique basé sur un hash MD5 du contenu."""
    raw = f"{source}|p{page}|i{index}|{text[:80]}"
    return hashlib.md5(raw.encode("utf-8")).hexdigest()


def chunk_pages(cleaned_pages: list[dict]) -> list[dict]:
    """
    Convertit les tableaux en phrases narratives puis découpe en chunks.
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
        meta        = page["metadata"]
        source      = meta["source"]
        page_number = meta["page"]

        # Conversion du tableau brut en texte narratif
        formatted_text = format_table(page_number, page["content"])

        fragments = splitter.split_text(formatted_text)

        for fragment in fragments:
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
    pages         = extract_selected_pages(PDF_PATH, SELECTED_PAGES)
    cleaned_pages = clean_doc2_pages(pages)
    chunks        = chunk_pages(cleaned_pages)

    save_chunks(chunks, OUTPUT_PATH)

    sizes = [len(c["content"]) for c in chunks]

    print(f"\n=== Bilan du chunking v2 ===")
    print(f"  Pages traitees         : {SELECTED_PAGES}")
    print(f"  Nombre total de chunks : {len(chunks)}")
    print(f"  Taille min             : {min(sizes)} caracteres")
    print(f"  Taille max             : {max(sizes)} caracteres")
    print(f"  Taille moyenne         : {sum(sizes) // len(sizes)} caracteres")
    print(f"\n  Distribution :")
    print(f"    < 200 caracteres  : {sum(1 for s in sizes if s < 200)}")
    print(f"    200-600           : {sum(1 for s in sizes if 200 <= s < 600)}")
    print(f"    600-800           : {sum(1 for s in sizes if 600 <= s < 800)}")
    print(f"    > 800 caracteres  : {sum(1 for s in sizes if s > 800)}")

    ids = [c["metadata"]["chunk_id"] for c in chunks]
    if len(ids) == len(set(ids)):
        print(f"\n  Aucun chunk duplique.")
    else:
        print(f"\n  ATTENTION : {len(ids)-len(set(ids))} chunk(s) duplique(s).")

    print(f"\n=== Apercu des 2 premiers chunks ===\n")
    for i, chunk in enumerate(chunks[:2]):
        meta = chunk["metadata"]
        print(f"  --- Chunk {i} ---")
        print(f"  Page    : {meta['page']}")
        print(f"  Taille  : {len(chunk['content'])} caracteres")
        print(f"  Contenu :\n{chunk['content'][:500]}")
        print()
