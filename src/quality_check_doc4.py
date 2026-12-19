"""
quality_check_doc4.py
---------------------
Contrôle qualité des chunks du document 4.
"""

import json, sys
from pathlib import Path

BASE_DIR    = Path(__file__).resolve().parent.parent
CHUNKS_PATH = BASE_DIR / "data" / "processed" / "chunks" / "document_4_chunks.json"

REQUIRED_KEYS = ["document_id","document_name","source","page","doc_date",
                 "author","language","chunk_id","chunk_index"]

EXPECTED_PAGES = {1,4,5,6,7,8,9,10,11,12,13,15,16}

KEY_CHECKS = [
    (1,  "10 septembre 2026",        "Date alerte Vigipirate"),
    (1,  "01 décembre 2026",          "Date mise à jour sécurité"),
    (4,  "formellement déconseillées","Zones rouges"),
    (4,  "13/03/2026",                "Date zones vigilance"),
    (5,  "Bardo",                     "Attentat Bardo"),
    (7,  "tous les visiteurs",        "Règle universelle passeport"),
    (7,  "ressortissants français",   "Règle spécifique Français"),
    (7,  "1er janvier 2025",          "Date validité passeport"),
    (9,  "Hépatite A",                "Vaccination"),
    (12, "accident",                  "Transports"),
    (15, "197",                       "Police secours"),
    (15, "190",                       "SAMU"),
    (16, "place de l'Indépendance",   "Adresse ambassade"),
    (16, "04 décembre 2026",          "Date ambassade"),
]

if __name__ == "__main__":
    if not CHUNKS_PATH.exists():
        print("Erreur : document_4_chunks.json introuvable.")
        sys.exit(1)

    with open(CHUNKS_PATH, encoding="utf-8") as f:
        chunks = json.load(f)

    print("=== Rapport qualite — Document 4 ===\n")
    print(f"  Chunks totaux : {len(chunks)}")

    # Vides
    empty = [c for c in chunks if not c.get("content","").strip()]
    print(f"  Chunks vides  : {len(empty)}")

    # Métadonnées
    meta_errors = 0
    for c in chunks:
        for k in REQUIRED_KEYS:
            if k not in c.get("metadata",{}):
                meta_errors += 1
    print(f"  Erreurs meta  : {meta_errors}")

    # Doublons
    ids = [c["metadata"]["chunk_id"] for c in chunks]
    print(f"  Doublons      : {len(ids)-len(set(ids))}")

    # Pages
    pages_found = set(c["metadata"]["page"] for c in chunks)
    missing = EXPECTED_PAGES - pages_found
    print(f"  Pages manquantes : {sorted(missing) if missing else 'aucune'}")

    # Contenu clé
    print("\n  Contenu cle :")
    all_ok = True
    for pnum, value, desc in KEY_CHECKS:
        pc = [c for c in chunks if c["metadata"]["page"] == pnum]
        found = any(value.lower() in c["content"].lower() for c in pc)
        if not found:
            found = any(value.lower() in c["content"].replace("\n"," ").lower() for c in pc)
        status = "OK  " if found else "MISS"
        if not found: all_ok = False
        print(f"    {status} : {desc} (page {pnum})")

    print(f"\n  Bilan : {'OK' if all_ok and not empty and not meta_errors else 'ECHEC'}")
