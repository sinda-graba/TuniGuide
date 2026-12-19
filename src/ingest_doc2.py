"""
ingest_doc2.py
--------------
Étapes H et I — Génération des embeddings et intégration dans ChromaDB.

Charge les chunks du document 2 depuis document_2_chunks.json
et les ajoute à la collection existante 'tuniguide_documents'.

Règles importantes :
  - Ne supprime pas la collection existante.
  - Ne réinitialise pas ChromaDB.
  - Ne touche pas aux 118 chunks du document 1.
  - Ignore les doublons (via chunk_id) en cas de réexécution.
  - Vérifie que les deux documents coexistent dans la même collection.
"""

import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from embeddings import get_embedding_model
from vector_store import get_vector_store, ingest_chunks, delete_document_chunks, COLLECTION_NAME

BASE_DIR    = Path(__file__).resolve().parent.parent
CHUNKS_PATH = BASE_DIR / "data" / "processed" / "chunks" / "document_2_chunks.json"


if __name__ == "__main__":

    # ── Chargement des chunks ─────────────────────────────────────────────
    if not CHUNKS_PATH.exists():
        print("Erreur : document_2_chunks.json introuvable.")
        print("Executer chunker_doc2.py d'abord.")
        sys.exit(1)

    with open(CHUNKS_PATH, encoding="utf-8") as f:
        chunks = json.load(f)

    print(f"Chunks charges : {len(chunks)}")

    # ── Chargement du modele et de la base ───────────────────────────────
    print("\nChargement du modele d'embeddings...")
    model = get_embedding_model()

    print(f"\nConnexion a ChromaDB (collection : {COLLECTION_NAME})...")
    vs = get_vector_store(embedding_model=model)

    # Etat avant ingestion
    before = len(vs.get(include=[])["ids"])
    print(f"Vecteurs presents avant ingestion : {before}")

    # ── Suppression des anciens chunks du document 2 ─────────────────────
    print("\nSuppression des anciens chunks du document 2...")
    deleted = delete_document_chunks(vs, "document_2")
    after_delete = len(vs.get(include=[])["ids"])
    print(f"  Chunks supprimes : {deleted}")
    print(f"  Vecteurs restants : {after_delete}")

    # ── Ingestion ────────────────────────────────────────────────────────
    print("\nIngestion du document 2 (version amelioree)...")
    result = ingest_chunks(chunks, vs)

    print(f"\n=== Resultat de l'ingestion ===")
    print(f"  Chunks ajoutes  : {result['added']}")
    print(f"  Chunks ignores  : {result['skipped']} (deja presents)")
    print(f"  Total en base   : {result['total']}")

    # ── Verification de coexistence des deux documents ───────────────────
    print(f"\n=== Verification de coexistence des documents ===")

    all_meta = vs.get(include=["metadatas"])["metadatas"]

    doc1_chunks = [m for m in all_meta if m.get("document_id") == "document_1_tunisia_guide"]
    doc2_chunks = [m for m in all_meta if m.get("document_id") == "document_2"]

    print(f"  Document 1 (Tunisia Guide 2024) : {len(doc1_chunks)} chunks")
    print(f"  Document 2 (ONTT Chiffres 2023) : {len(doc2_chunks)} chunks")
    print(f"  Total                           : {len(all_meta)} chunks")

    if len(doc1_chunks) == 118 and len(doc2_chunks) == len(chunks):
        print("\n  Les deux documents coexistent correctement dans ChromaDB.")
        print(f"  Document 1 : 118 chunks (inchange)")
        print(f"  Document 2 : {len(doc2_chunks)} chunks (version amelioree avec texte narratif)")
    else:
        print("\n  ATTENTION : nombre de chunks inattendu, verifier l'ingestion.")

    # ── Verification des metadonnees du document 2 ───────────────────────
    print(f"\n=== Echantillon de metadonnees — Document 2 (3 premiers) ===")

    sample = vs.get(
        where={"document_id": "document_2"},
        limit=3,
        include=["metadatas", "documents"],
    )

    for i in range(len(sample["ids"])):
        print(f"\n  ID       : {sample['ids'][i]}")
        print(f"  Source   : {sample['metadatas'][i].get('source')}")
        print(f"  Page     : {sample['metadatas'][i].get('page')}")
        print(f"  Doc date : {sample['metadatas'][i].get('doc_date')}")
        print(f"  Language : {sample['metadatas'][i].get('language')}")
        print(f"  Extrait  : {sample['documents'][i][:150]}...")
