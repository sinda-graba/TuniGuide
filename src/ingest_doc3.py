"""
ingest_doc3.py
--------------
Étape F — Ingestion du document 3 dans ChromaDB.

Charge les chunks depuis document_3_chunks.json et les ajoute
à la collection existante 'tuniguide_documents'.

Règles importantes :
  - Ne supprime pas la collection existante.
  - Ne touche pas aux chunks des documents 1 et 2.
  - Supprime les anciens chunks de document_3 avant réingestion
    (via delete_document_chunks) pour éviter les doublons résiduels.
  - Vérifie la coexistence des trois documents après ingestion.
"""

import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from embeddings import get_embedding_model
from vector_store import (
    get_vector_store,
    ingest_chunks,
    delete_document_chunks,
    COLLECTION_NAME,
)

BASE_DIR    = Path(__file__).resolve().parent.parent
CHUNKS_PATH = BASE_DIR / "data" / "processed" / "chunks" / "document_3_chunks.json"


if __name__ == "__main__":

    # ── Chargement des chunks ─────────────────────────────────────────────
    if not CHUNKS_PATH.exists():
        print("Erreur : document_3_chunks.json introuvable.")
        print("Exécuter chunker_doc3.py d'abord.")
        sys.exit(1)

    with open(CHUNKS_PATH, encoding="utf-8") as f:
        chunks = json.load(f)

    print(f"Chunks chargés : {len(chunks)}")

    # ── Chargement du modèle et de la base ────────────────────────────────
    print("\nChargement du modèle d'embeddings...")
    model = get_embedding_model()

    print(f"\nConnexion à ChromaDB (collection : {COLLECTION_NAME})...")
    vs = get_vector_store(embedding_model=model)

    before = len(vs.get(include=[])["ids"])
    print(f"Vecteurs présents avant ingestion : {before}")

    # ── Suppression des anciens chunks du document 3 ──────────────────────
    print("\nSuppression des anciens chunks du document 3 (si présents)...")
    deleted = delete_document_chunks(vs, "document_3")
    after_delete = len(vs.get(include=[])["ids"])
    print(f"  Chunks supprimés  : {deleted}")
    print(f"  Vecteurs restants : {after_delete}")

    # ── Ingestion ─────────────────────────────────────────────────────────
    print("\nIngestion du document 3...")
    result = ingest_chunks(chunks, vs)

    print(f"\n=== Résultat de l'ingestion ===")
    print(f"  Chunks ajoutés  : {result['added']}")
    print(f"  Chunks ignorés  : {result['skipped']} (déjà présents)")
    print(f"  Total en base   : {result['total']}")

    # ── Vérification de coexistence des trois documents ───────────────────
    print(f"\n=== Vérification de coexistence des trois documents ===")

    all_meta = vs.get(include=["metadatas"])["metadatas"]

    doc1 = [m for m in all_meta if m.get("document_id") == "document_1_tunisia_guide"]
    doc2 = [m for m in all_meta if m.get("document_id") == "document_2"]
    doc3 = [m for m in all_meta if m.get("document_id") == "document_3"]

    print(f"  Document 1 (Tunisia Guide 2024, EN)   : {len(doc1)} chunks")
    print(f"  Document 2 (ONTT Chiffres 2023, FR)   : {len(doc2)} chunks")
    print(f"  Document 3 (Catalogue Nature 2016, FR): {len(doc3)} chunks")
    print(f"  Total                                 : {len(all_meta)} chunks")

    expected_total = 118 + 38 + len(chunks)
    if (len(doc1) == 118
            and len(doc2) == 38
            and len(doc3) == len(chunks)
            and len(all_meta) == expected_total):
        print(f"\n  Les trois documents coexistent correctement dans ChromaDB.")
    else:
        print(f"\n  ATTENTION : nombre de chunks inattendu.")
        print(f"  Attendu : doc1=118, doc2=38, doc3={len(chunks)}, "
              f"total={expected_total}")

    # ── Échantillon de métadonnées du document 3 ─────────────────────────
    print(f"\n=== Échantillon de métadonnées — Document 3 (3 premiers) ===")
    sample = vs.get(
        where={"document_id": "document_3"},
        limit=3,
        include=["metadatas", "documents"],
    )
    for i in range(len(sample["ids"])):
        print(f"\n  ID         : {sample['ids'][i]}")
        print(f"  Source     : {sample['metadatas'][i].get('source')}")
        print(f"  Page       : {sample['metadatas'][i].get('page')}")
        print(f"  Doc date   : {sample['metadatas'][i].get('doc_date')}")
        print(f"  Language   : {sample['metadatas'][i].get('language')}")
        print(f"  Extrait    : {sample['documents'][i][:120]}...")
