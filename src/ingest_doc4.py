"""
ingest_doc4.py
--------------
Ingestion du document 4 dans ChromaDB.
Préserve les 197 chunks existants (documents 1, 2, 3).
"""

import sys, json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from embeddings import get_embedding_model
from vector_store import get_vector_store, ingest_chunks, delete_document_chunks, COLLECTION_NAME

BASE_DIR    = Path(__file__).resolve().parent.parent
CHUNKS_PATH = BASE_DIR / "data" / "processed" / "chunks" / "document_4_chunks.json"

if __name__ == "__main__":
    if not CHUNKS_PATH.exists():
        print("Erreur : document_4_chunks.json introuvable. Lancer chunker_doc4.py d'abord.")
        sys.exit(1)

    with open(CHUNKS_PATH, encoding="utf-8") as f:
        chunks = json.load(f)
    print(f"Chunks charges : {len(chunks)}")

    print("Chargement embeddings...")
    model = get_embedding_model()
    vs    = get_vector_store(embedding_model=model)

    before  = len(vs.get(include=[])["ids"])
    print(f"Vecteurs avant : {before}")

    deleted = delete_document_chunks(vs, "document_4")
    print(f"Anciens chunks document_4 supprimes : {deleted}")

    result = ingest_chunks(chunks, vs)
    print(f"Chunks ajoutes  : {result['added']}")
    print(f"Total en base   : {result['total']}")

    all_meta = vs.get(include=["metadatas"])["metadatas"]
    d1 = sum(1 for m in all_meta if m.get("document_id") == "document_1_tunisia_guide")
    d2 = sum(1 for m in all_meta if m.get("document_id") == "document_2")
    d3 = sum(1 for m in all_meta if m.get("document_id") == "document_3")
    d4 = sum(1 for m in all_meta if m.get("document_id") == "document_4")
    print(f"\nDocument 1 : {d1} chunks")
    print(f"Document 2 : {d2} chunks")
    print(f"Document 3 : {d3} chunks")
    print(f"Document 4 : {d4} chunks")
    print(f"Total      : {len(all_meta)} chunks")

    if d1 == 118 and d2 == 38 and d3 == 41 and d4 == len(chunks):
        print("\nOK : tous les documents presents et conformes.")
    else:
        print("\nATTENTION : verifier les nombres.")
