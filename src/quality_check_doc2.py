"""
quality_check_doc2.py
---------------------
Étape F — Contrôle de qualité du document 2 après nettoyage.

Vérifie pour chaque page sélectionnée :
  - Le volume de texte (caractères).
  - La présence des valeurs clés attendues.
  - L'absence de caractères suspects résiduels.
  - La préservation des nombres et noms géographiques importants.

Produit un rapport de qualité.
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_doc2 import extract_selected_pages, PDF_PATH, SELECTED_PAGES
from cleaner_doc2 import clean_doc2_pages

# ── Valeurs attendues par page (vérification de préservation) ────────────────
# Format : {page_number: [(valeur_attendue, description)]}
EXPECTED_VALUES = {
    5: [
        ("230 726",          "Total général des lits"),
        ("DJERBA-ZARZIS",    "Région Djerba-Zarzis"),
        ("NABEUL-HAMMAMET",  "Région Nabeul-Hammamet"),
        ("ÉTABLISSEMENTS",   "Mot avec accent É"),
        ("53 114",           "Lits Djerba-Zarzis"),
    ],
    7: [
        ("1 015 725",        "Arrivées françaises 2023"),
        ("9 370 511",        "Total général 2023"),
        ("FRANÇAIS",         "Nationalité avec accent"),
        ("3 038 002",        "Arrivées algériennes 2023"),
        ("57,4",             "Ecart % total non-résidents"),
    ],
    14: [
        ("DJERBA-ZARZIS",    "Région Djerba-Zarzis"),
        ("6,5",              "Durée séjour Djerba 2023"),
        ("7,6",              "Durée séjour Mahdia 2023"),
        ("TOTAL GENERAL",    "Ligne total"),
        ("5,1",              "Durée moyenne 2023"),
        ("unité",            "Unité avec accent"),
    ],
    21: [
        ("251 316",          "Visiteurs Colisée El Jem 2023"),
        ("1 110 414",        "Total visiteurs 2023"),
        ("Musée Carthage",   "Site avec accent"),
        ("Dougga",           "Site Dougga"),
        ("Kélibia",          "Fort avec accent"),
        ("Néapolis",         "Site avec accent"),
    ],
}

# ── Caractères suspects à détecter ───────────────────────────────────────────
SUSPICIOUS = re.compile(r"[ÞÚÈáãþ¯Æ]")


def check_page(page: dict) -> dict:
    """Vérifie la qualité d'une page nettoyée."""
    meta    = page["metadata"]
    content = page["content"]
    pnum    = meta["page"]

    result = {
        "page":           pnum,
        "chars":          len(content),
        "suspicious":     len(SUSPICIOUS.findall(content)),
        "checks":         [],
        "all_passed":     True,
    }

    expected = EXPECTED_VALUES.get(pnum, [])
    for value, description in expected:
        found = value in content
        result["checks"].append({
            "description": description,
            "value":       value,
            "found":       found,
        })
        if not found:
            result["all_passed"] = False

    return result


if __name__ == "__main__":
    pages         = extract_selected_pages(PDF_PATH, SELECTED_PAGES)
    cleaned_pages = clean_doc2_pages(pages)

    print("=" * 65)
    print("  RAPPORT DE QUALITE — DOCUMENT 2")
    print("=" * 65)
    print(f"\n  Fichier  : document_2_tourisme_chiffres.pdf")
    print(f"  Pages    : {SELECTED_PAGES}")
    print(f"  Source   : ONTT — Extrait Tourisme en Chiffres 2023\n")

    all_ok = True

    for page in cleaned_pages:
        result = check_page(page)
        status = "OK" if result["all_passed"] else "PROBLEME"
        susp   = result["suspicious"]

        print(f"  {'─' * 55}")
        print(f"  Page {result['page']}  |  {result['chars']} caracteres  "
              f"|  {susp} suspect(s)  |  [{status}]")

        for check in result["checks"]:
            icon = "  OK " if check["found"] else "  MANQUANT"
            print(f"    {icon} : {check['description']} ({repr(check['value'])})")

        if not result["all_passed"]:
            all_ok = False

    print(f"\n  {'─' * 55}")
    print(f"\n  BILAN GLOBAL :")

    if all_ok:
        print("  Toutes les verifications sont passees.")
        print("  Les 4 pages sont propres et prates pour le chunking.")
    else:
        print("  Certaines verifications ont echoue.")
        print("  Revoir le nettoyage avant de continuer.")

    print(f"\n{'=' * 65}")
