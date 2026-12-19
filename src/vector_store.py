"""
vector_store.py
---------------
Gère le stockage et la récupération des chunks dans ChromaDB.

La base vectorielle est persistée dans le dossier vectorstore/.
La collection s'appelle 'tuniguide_documents'.

Fonctions principales :
  - get_vector_store()       : charge ou crée la collection ChromaDB.
  - ingest_chunks()          : ajoute les chunks d'un document à la base.
  - delete_document_chunks() : supprime tous les chunks d'un document_id.
  - get_retriever()          : retourne un retriever LangChain prêt à l'emploi.

Gestion des doublons :
  Chaque chunk possède un 'chunk_id' basé sur son contenu (hash MD5).
  Avant d'ajouter un chunk, on vérifie s'il est déjà présent dans la
  collection. Les doublons sont ignorés silencieusement.
"""

import sys
import json
from pathlib import Path

from langchain_chroma import Chroma

sys.path.insert(0, str(Path(__file__).resolve().parent))
from embeddings import get_embedding_model

# ── Chemins ──────────────────────────────────────────────────────────────────
BASE_DIR        = Path(__file__).resolve().parent.parent
VECTORSTORE_DIR = BASE_DIR / "vectorstore"
CHUNKS_DIR      = BASE_DIR / "data" / "processed" / "chunks"

VECTORSTORE_DIR.mkdir(parents=True, exist_ok=True)

# ── Paramètres ChromaDB ──────────────────────────────────────────────────────
COLLECTION_NAME = "tuniguide_documents"


def get_vector_store(embedding_model=None) -> Chroma:
    """
    Charge la collection ChromaDB existante ou en crée une nouvelle.

    Si embedding_model est None, le modèle est chargé automatiquement.
    Passer le modèle en paramètre évite de le recharger si on l'a déjà.
    """
    if embedding_model is None:
        embedding_model = get_embedding_model()

    vector_store = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embedding_model,
        persist_directory=str(VECTORSTORE_DIR),
    )

    return vector_store


def ingest_chunks(chunks: list[dict], vector_store: Chroma) -> dict:
    """
    Ajoute les chunks à la collection ChromaDB.

    Vérifie les doublons via le chunk_id avant chaque insertion.
    Retourne un résumé : nombre ajoutés, ignorés, total en base.
    """
    added   = 0
    skipped = 0

    # Récupérer les IDs déjà présents dans la collection
    existing = vector_store.get(include=[])
    existing_ids = set(existing["ids"])

    # Préparer les listes pour l'ajout par lot
    texts_to_add    = []
    metadatas_to_add = []
    ids_to_add      = []

    for chunk in chunks:
        chunk_id = chunk["metadata"]["chunk_id"]

        if chunk_id in existing_ids:
            skipped += 1
            continue

        # ChromaDB n'accepte que des métadonnées de type str, int, float ou bool.
        # On convertit la liste 'pages' en chaîne de caractères.
        meta = dict(chunk["metadata"])
        if "pages" in meta and isinstance(meta["pages"], list):
            meta["pages"] = ",".join(str(p) for p in meta["pages"])

        texts_to_add.append(chunk["content"])
        metadatas_to_add.append(meta)
        ids_to_add.append(chunk_id)

    if texts_to_add:
        vector_store.add_texts(
            texts=texts_to_add,
            metadatas=metadatas_to_add,
            ids=ids_to_add,
        )
        added = len(texts_to_add)

    total = vector_store.get(include=[])
    total_count = len(total["ids"])

    return {
        "added":   added,
        "skipped": skipped,
        "total":   total_count,
    }


def get_retriever(vector_store: Chroma, k: int = 4):
    """
    Retourne un retriever LangChain qui récupère les k chunks
    les plus proches sémantiquement d'une requête.
    """
    return vector_store.as_retriever(
        search_type="similarity",
        search_kwargs={"k": k},
    )


def delete_document_chunks(vector_store: Chroma, document_id: str) -> int:
    """
    Supprime tous les chunks appartenant à un document_id donné.
    Retourne le nombre de chunks supprimés.

    Utilisation typique : supprimer une ancienne version d'un document
    avant de réingérer sa version améliorée.
    """
    # Récupérer les IDs des chunks du document
    result = vector_store.get(
        where={"document_id": document_id},
        include=[],
    )
    ids_to_delete = result["ids"]

    if not ids_to_delete:
        return 0

    # Suppression par lots de 100 (limite ChromaDB)
    batch_size = 100
    for i in range(0, len(ids_to_delete), batch_size):
        batch = ids_to_delete[i:i + batch_size]
        vector_store.delete(ids=batch)

    return len(ids_to_delete)


# ── Vérification ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    # Charger le modèle une seule fois
    print("Chargement du modèle d'embeddings...")
    model = get_embedding_model()

    # Charger ou créer la base vectorielle
    print(f"\nConnexion à ChromaDB (collection : {COLLECTION_NAME})...")
    vs = get_vector_store(embedding_model=model)

    # Charger les chunks du premier document
    chunks_path = CHUNKS_DIR / "document_1_chunks.json"
    if not chunks_path.exists():
        print("Erreur : fichier de chunks introuvable. Exécuter chunker.py d'abord.")
        sys.exit(1)

    with open(chunks_path, encoding="utf-8") as f:
        chunks = json.load(f)

    print(f"Chunks chargés : {len(chunks)}")

    # Ingestion
    print("\nIngestion dans ChromaDB...")
    result = ingest_chunks(chunks, vs)

    print(f"\n=== Résultat de l'ingestion ===")
    print(f"  Chunks ajoutés  : {result['added']}")
    print(f"  Chunks ignorés  : {result['skipped']} (déjà présents)")
    print(f"  Total en base   : {result['total']}")

    # Vérification de la persistance
    print(f"\n=== Vérification de la persistance ===")
    vs2 = get_vector_store(embedding_model=model)
    count2 = len(vs2.get(include=[])["ids"])
    print(f"  Rechargement de la base : {count2} vecteurs trouvés.")

    if count2 == result["total"]:
        print("  ✓ Persistance confirmée.")
    else:
        print("  ⚠ Écart détecté — vérifier la configuration.")

    # Vérification des métadonnées sur un échantillon
    print(f"\n=== Échantillon de métadonnées (3 premiers chunks) ===")
    sample = vs2.get(limit=3, include=["metadatas", "documents"])
    for i in range(len(sample["ids"])):
        print(f"\n  ID       : {sample['ids'][i]}")
        print(f"  Source   : {sample['metadatas'][i].get('source')}")
        print(f"  Page     : {sample['metadatas'][i].get('page')}")
        print(f"  Doc date : {sample['metadatas'][i].get('doc_date')}")
        print(f"  Extrait  : {sample['documents'][i][:120]}...")
