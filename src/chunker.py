"""
chunker.py
----------
Découpe le texte nettoyé en chunks adaptés au pipeline RAG.

Utilise RecursiveCharacterTextSplitter de LangChain, qui essaie de
couper le texte en respectant l'ordre de priorité suivant :
  1. Paragraphes  (\n\n)
  2. Lignes       (\n)
  3. Phrases      (. )
  4. Mots         ( )

Chaque chunk produit contient :
  - 'content'    : le texte du chunk
  - 'metadata'   : source, page(s), content_type, chunk_id, doc_date
"""

import sys
import json
import hashlib
from pathlib import Path

from langchain_text_splitters import RecursiveCharacterTextSplitter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from loader import extract_pdf, DATA_DIR
from cleaner import clean_pages

# ── Paramètres du chunking ────────────────────────────────────────────────────
CHUNK_SIZE    = 800
CHUNK_OVERLAP = 150

# ── Métadonnées fixes du premier document ────────────────────────────────────
DOC_METADATA = {
    "document_id": "document_1_tunisia_guide",
    "doc_date":    "2024-02-15",
    "author":      "Carthage Group",
    "language":    "en",
}


def make_chunk_id(source: str, page: int, index: int, text: str) -> str:
    """
    Génère un identifiant unique pour un chunk.
    Basé sur un hash MD5 du contenu pour détecter les doublons
    lors d'une réingestion.
    """
    raw = f"{source}|p{page}|i{index}|{text[:80]}"
    return hashlib.md5(raw.encode("utf-8")).hexdigest()


# ── Pages à exclure du chunking ──────────────────────────────────────────────
# La page 1 contient la page de couverture et la table des matières.
# Ces éléments ne contiennent pas d'information répondant aux questions
# des utilisateurs ; les inclure produirait des chunks de puces isolées.
EXCLUDED_PAGES = {
    ("document_1_tunisia_guide.pdf", 1),
}


def chunk_pages(cleaned_pages: list[dict]) -> list[dict]:
    """
    Découpe chaque page nettoyée en chunks.

    Pour les notes manuelles (content_type == 'manual_note'), le texte
    est suffisamment court pour tenir en un seul chunk ; on ne le découpe
    pas mais on lui applique le même format que les autres chunks.

    Retourne une liste de dicts avec 'content' et 'metadata'.
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size    = CHUNK_SIZE,
        chunk_overlap = CHUNK_OVERLAP,
        separators    = ["\n\n", "\n", ". ", " ", ""],
        length_function = len,
    )

    all_chunks = []
    chunk_index = 0  # index global sur l'ensemble du document

    for page in cleaned_pages:
        text         = page["content"]
        meta         = page["metadata"]
        source       = meta["source"]
        page_number  = meta["page"]
        content_type = meta["content_type"]

        # Ignorer les pages exclues
        if (source, page_number) in EXCLUDED_PAGES:
            continue

        if content_type == "manual_note":
            # La note manuelle est courte : un seul chunk, pas de découpage
            chunk_id = make_chunk_id(source, page_number, chunk_index, text)
            all_chunks.append({
                "content": text,
                "metadata": {
                    **DOC_METADATA,
                    "source":       source,
                    "page":         page_number,
                    "pages":        [page_number],
                    "content_type": content_type,
                    "chunk_id":     chunk_id,
                    "chunk_index":  chunk_index,
                }
            })
            chunk_index += 1

        else:
            # Découpage normal
            fragments = splitter.split_text(text)

            for fragment in fragments:
                chunk_id = make_chunk_id(source, page_number, chunk_index, fragment)
                all_chunks.append({
                    "content": fragment,
                    "metadata": {
                        **DOC_METADATA,
                        "source":       source,
                        "page":         page_number,
                        "pages":        [page_number],
                        "content_type": content_type,
                        "chunk_id":     chunk_id,
                        "chunk_index":  chunk_index,
                    }
                })
                chunk_index += 1

    return all_chunks


def save_chunks(chunks: list[dict], output_path: Path) -> None:
    """Sauvegarde les chunks au format JSON pour inspection."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(chunks, f, ensure_ascii=False, indent=2)
    print(f"Chunks sauvegardés : {output_path}")


# ── Vérification ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    pdf_path = DATA_DIR / "document_1_tunisia_guide.pdf"

    if not pdf_path.exists():
        print("Erreur : fichier PDF introuvable.")
        sys.exit(1)

    # Pipeline complet
    pages         = extract_pdf(pdf_path)
    cleaned_pages = clean_pages(pages)
    chunks        = chunk_pages(cleaned_pages)

    # Sauvegarde
    output_path = (
        Path(__file__).resolve().parent.parent
        / "data" / "processed" / "chunks"
        / "document_1_chunks.json"
    )
    save_chunks(chunks, output_path)

    # Bilan
    sizes = [len(c["content"]) for c in chunks]
    print(f"\n=== Bilan du chunking ===")
    print(f"  Pages exclues          : {sorted(p for _, p in EXCLUDED_PAGES)}")
    print(f"  Nombre total de chunks : {len(chunks)}")
    print(f"  Taille min             : {min(sizes)} caractères")
    print(f"  Taille max             : {max(sizes)} caractères")
    print(f"  Taille moyenne         : {sum(sizes) // len(sizes)} caractères")

    # Distribution des tailles
    print(f"\n  Distribution :")
    print(f"    < 200 caractères  : {sum(1 for s in sizes if s < 200)}")
    print(f"    200–400           : {sum(1 for s in sizes if 200 <= s < 400)}")
    print(f"    400–600           : {sum(1 for s in sizes if 400 <= s < 600)}")
    print(f"    600–800           : {sum(1 for s in sizes if 600 <= s < 800)}")
    print(f"    > 800 caractères  : {sum(1 for s in sizes if s > 800)}")

    # Vérification des doublons (chunk_id identiques)
    ids = [c["metadata"]["chunk_id"] for c in chunks]
    duplicates = len(ids) - len(set(ids))
    if duplicates == 0:
        print(f"\n  ✓ Aucun chunk dupliqué.")
    else:
        print(f"\n  ⚠ {duplicates} chunk(s) dupliqué(s) détecté(s).")

    # Aperçu des 3 premiers chunks
    print(f"\n=== Aperçu des 3 premiers chunks ===\n")
    for i, chunk in enumerate(chunks[:3]):
        meta = chunk["metadata"]
        print(f"  --- Chunk {i} ---")
        print(f"  Page       : {meta['page']}")
        print(f"  Type       : {meta['content_type']}")
        print(f"  Taille     : {len(chunk['content'])} caractères")
        print(f"  ID         : {meta['chunk_id']}")
        print(f"  Contenu    :\n{chunk['content'][:300]}")
        print()
