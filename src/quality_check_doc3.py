"""
quality_check_doc3.py
---------------------
Étape E — Contrôle qualité des chunks du document 3.

Vérifie :
  1. Nombre total de chunks et absence de chunks vides.
  2. Présence et cohérence des métadonnées obligatoires.
  3. Absence de doublons (chunk_id).
  4. Correspondance entre numéros de pages et pages sélectionnées.
  5. Conservation des informations clés (noms de parcs, espèces, données).
  6. Cohérence du contenu (pas de fragments incompréhensibles).

Produit un rapport de qualité.
"""

import json
import sys
from pathlib import Path

BASE_DIR    = Path(__file__).resolve().parent.parent
CHUNKS_PATH = BASE_DIR / "data" / "processed" / "chunks" / "document_3_chunks.json"

# Pages attendues dans les chunks
EXPECTED_PAGES = {
    3, 6, 8, 10, 12, 14,
    17, 18, 19, 20, 21, 22, 23,
    24, 25, 26, 27, 28, 29,
    30, 31, 32, 33, 34,
}

# Métadonnées obligatoires sur chaque chunk
REQUIRED_METADATA = [
    "document_id", "document_name", "source", "page",
    "doc_date", "author", "language", "chunk_id", "chunk_index",
]

# Valeurs clés attendues dans les chunks (contenu, page)
KEY_CONTENT_CHECKS = [
    ("parc",             3,  "Mention de parc — page 3"),
    ("Ichkeul",         20,  "Parc Ichkeul — page 20"),
    ("Patrimoine",      20,  "UNESCO — page 20"),
    ("Bouhedma",        28,  "Parc Bouhedma — page 28"),
    ("addax",           28,  "Antilope addax — page 28"),
    ("Sahara",          32,  "Sahara — page 32"),
    ("fouette-queue",   32,  "Lézard fouette-queue — page 32"),
    ("163 155",         34,  "Superficie Tunisie — page 34"),
    ("Dinar",           34,  "Monnaie — page 34"),
    ("17 parcs",         8,  "17 parcs nationaux — page 8"),
]


if __name__ == "__main__":
    if not CHUNKS_PATH.exists():
        print("ERREUR : document_3_chunks.json introuvable.")
        print("Exécuter chunker_doc3.py d'abord.")
        sys.exit(1)

    with open(CHUNKS_PATH, encoding="utf-8") as f:
        chunks = json.load(f)

    print("=" * 60)
    print("  RAPPORT DE QUALITÉ — DOCUMENT 3")
    print("=" * 60)

    all_ok = True

    # ── 1. Nombre de chunks et chunks vides ──────────────────────────────
    print(f"\n  Nombre total de chunks : {len(chunks)}")
    empty = [c for c in chunks if not c.get("content", "").strip()]
    if empty:
        print(f"  ATTENTION : {len(empty)} chunk(s) vide(s) détecté(s).")
        all_ok = False
    else:
        print(f"  Aucun chunk vide.")

    # ── 2. Métadonnées obligatoires ───────────────────────────────────────
    print(f"\n  Vérification des métadonnées :")
    meta_errors = 0
    for c in chunks:
        meta = c.get("metadata", {})
        for key in REQUIRED_METADATA:
            if key not in meta or meta[key] is None or meta[key] == "":
                print(f"    MANQUANT : chunk_index={meta.get('chunk_index','?')} "
                      f"— clé '{key}' absente ou vide")
                meta_errors += 1
    if meta_errors == 0:
        print(f"    Toutes les métadonnées obligatoires sont présentes.")
    else:
        all_ok = False

    # Vérifier les valeurs fixes
    for c in chunks:
        meta = c["metadata"]
        if meta.get("document_id") != "document_3":
            print(f"    ERREUR document_id : {meta.get('document_id')}")
            all_ok = False
            break
        if meta.get("language") != "fr":
            print(f"    ERREUR language : {meta.get('language')}")
            all_ok = False
            break
    else:
        print(f"    document_id='document_3', language='fr' : corrects.")

    # ── 3. Doublons ───────────────────────────────────────────────────────
    ids = [c["metadata"]["chunk_id"] for c in chunks]
    duplicates = len(ids) - len(set(ids))
    print(f"\n  Doublons : {duplicates}")
    if duplicates > 0:
        all_ok = False

    # ── 4. Pages présentes et manquantes ─────────────────────────────────
    pages_found = set(c["metadata"]["page"] for c in chunks)
    missing     = EXPECTED_PAGES - pages_found
    unexpected  = pages_found - EXPECTED_PAGES
    print(f"\n  Pages couvertes : {sorted(pages_found)}")
    if missing:
        print(f"  MANQUANTES : {sorted(missing)}")
        all_ok = False
    if unexpected:
        print(f"  INATTENDUES : {sorted(unexpected)}")
    if not missing and not unexpected:
        print(f"  Toutes les pages attendues sont présentes.")

    # ── 5. Contenu clé présent ────────────────────────────────────────────
    print(f"\n  Vérification du contenu clé :")
    for keyword, expected_page, description in KEY_CONTENT_CHECKS:
        # Chercher dans les chunks de la page attendue
        page_chunks = [c for c in chunks if c["metadata"]["page"] == expected_page]
        found = any(
            keyword.lower() in c["content"].lower()
            for c in page_chunks
        )
        if found:
            print(f"    OK   : {description}")
        else:
            # Chercher dans tous les chunks (peut être sur une page voisine)
            found_any = any(
                keyword.lower() in c["content"].lower()
                for c in chunks
            )
            if found_any:
                print(f"    OK*  : {description} (trouvé sur une autre page)")
            else:
                print(f"    MISS : {description}")
                all_ok = False

    # ── 6. Fragments trop courts ──────────────────────────────────────────
    short = [c for c in chunks if len(c["content"].strip()) < 80]
    print(f"\n  Chunks < 80 caractères : {len(short)}")
    for c in short:
        print(f"    Page {c['metadata']['page']} : {repr(c['content'][:80])}")

    # ── Bilan ─────────────────────────────────────────────────────────────
    print(f"\n{'=' * 60}")
    if all_ok:
        print("  BILAN : Contrôle qualité réussi.")
        print("  Le document 3 est prêt pour l'ingestion dans ChromaDB.")
    else:
        print("  BILAN : Des problèmes ont été détectés.")
        print("  Revoir les points signalés avant l'ingestion.")
    print(f"{'=' * 60}")
