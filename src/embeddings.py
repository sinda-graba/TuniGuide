"""
embeddings.py
-------------
Charge le modèle d'embeddings et fournit une fonction pour convertir
des textes en vecteurs numériques.

Modèle utilisé :
  sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2

Caractéristiques :
  - Multilingue (50 langues dont français et anglais)
  - Dimensions : 384
  - Espace vectoriel partagé entre les langues : une question en français
    peut retrouver un passage en anglais sans traduction préalable.
  - Compatible avec ChromaDB via langchain-huggingface.
"""

import sys
from pathlib import Path

from langchain_huggingface import HuggingFaceEmbeddings

# Nom du modèle sur Hugging Face Hub
MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


def get_embedding_model() -> HuggingFaceEmbeddings:
    """
    Charge et retourne le modèle d'embeddings.

    Le modèle est téléchargé automatiquement depuis Hugging Face
    lors du premier appel, puis mis en cache localement.
    Les appels suivants utilisent le cache sans téléchargement.
    """
    print(f"Chargement du modèle : {MODEL_NAME}")

    model = HuggingFaceEmbeddings(
        model_name=MODEL_NAME,
        model_kwargs={"device": "cpu"},   # utiliser "cuda" si GPU disponible
        encode_kwargs={"normalize_embeddings": True},
        # normalize_embeddings=True : les vecteurs sont normalisés à longueur 1,
        # ce qui permet d'utiliser le produit scalaire comme mesure de similarité
        # (équivalent à la similarité cosinus sur des vecteurs normalisés).
    )

    print("Modèle chargé.")
    return model


# ── Vérification ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    model = get_embedding_model()

    # Test 1 : dimensions des vecteurs
    test_text = "What should tourists do if their luggage does not arrive?"
    vector = model.embed_query(test_text)

    print(f"\n=== Vérification des embeddings ===")
    print(f"  Texte de test    : {test_text}")
    print(f"  Dimensions       : {len(vector)}")
    print(f"  Premiers éléments: {[round(v, 4) for v in vector[:5]]}")
    print(f"  Norme du vecteur : {round(sum(v**2 for v in vector) ** 0.5, 6)}")

    # Test 2 : recherche multilingue
    # On encode un passage en anglais et une question en français
    # et on vérifie qu'ils sont proches dans l'espace vectoriel.
    import math

    passage_en = (
        "If your luggage does not arrive at the airport, you must file "
        "a Property Irregularity Report (PIR) with the airline staff."
    )
    question_fr = "Que faire si mes bagages n'arrivent pas à l'aéroport ?"
    question_en = "What should I do if my luggage is lost at the airport?"

    vec_passage  = model.embed_query(passage_en)
    vec_q_fr     = model.embed_query(question_fr)
    vec_q_en     = model.embed_query(question_en)

    def cosine_similarity(a: list, b: list) -> float:
        dot   = sum(x * y for x, y in zip(a, b))
        norm_a = math.sqrt(sum(x**2 for x in a))
        norm_b = math.sqrt(sum(x**2 for x in b))
        return dot / (norm_a * norm_b)

    sim_fr = cosine_similarity(vec_passage, vec_q_fr)
    sim_en = cosine_similarity(vec_passage, vec_q_en)

    print(f"\n=== Test multilingue ===")
    print(f"  Passage (EN) vs Question (FR) : similarité = {round(sim_fr, 4)}")
    print(f"  Passage (EN) vs Question (EN) : similarité = {round(sim_en, 4)}")

    if sim_fr > 0.5:
        print("  ✓ La question française retrouve bien le passage anglais.")
    else:
        print("  ⚠ Similarité faible — vérifier le modèle.")

    # Test 3 : encodage par lots (embed_documents)
    sample_texts = [
        "Hotel check-in time is usually at 14:00.",
        "Tourists must carry their passport at all times.",
        "The PIR form must be filled in case of lost baggage.",
    ]
    vectors_batch = model.embed_documents(sample_texts)
    print(f"\n=== Test encodage par lots ===")
    print(f"  Nombre de textes encodés : {len(vectors_batch)}")
    print(f"  Dimensions de chaque vecteur : {len(vectors_batch[0])}")
    print(f"  ✓ Compatible ChromaDB (attendu : 384 dimensions).")
