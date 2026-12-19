"""
extract_doc4.py
---------------
Extraction du texte des pages sélectionnées du document 4.

Document : Conseils aux voyageurs – Tunisie
Source   : Ministère de l'Europe et des Affaires étrangères (France)
Langue   : Français
Année    : 2026

Pages sélectionnées (13 pages) :
  - Intégrales : 1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13
  - Partielles  : 15 (numéros d'urgence), 16 (ambassade/consulat)

Pages exclues :
  - 2, 3  : vides (images de cartes de vigilance, contenu répété p.4)
  - 14    : services économiques franco-tunisiens, hors scope touristes
"""

from pathlib import Path
import pymupdf

BASE_DIR = Path(__file__).resolve().parent.parent
PDF_PATH = BASE_DIR / "data" / "raw" / "document_4_conseils_voyageurs_tunisie.pdf"

# Pages intégrales retenues
SELECTED_PAGES = [1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 15, 16]

# Pages exclues (documentées)
EXCLUDED_PAGES = [2, 3, 14]


def extract_selected_pages(pdf_path: Path,
                           page_numbers: list[int]) -> list[dict]:
    """
    Extrait le texte des pages sélectionnées uniquement.
    Retourne une liste de dicts avec content et metadata.
    """
    pages    = []
    document = pymupdf.open(pdf_path)
    filename = pdf_path.name

    for page_number in page_numbers:
        page   = document[page_number - 1]
        text   = page.get_text("text").strip()
        images = page.get_images(full=True)

        pages.append({
            "content": text,
            "metadata": {
                "source":       filename,
                "page":         page_number,
                "content_type": "extracted",
                "num_images":   len(images),
            }
        })

    document.close()
    return pages


if __name__ == "__main__":
    if not PDF_PATH.exists():
        print(f"ERREUR : fichier introuvable — {PDF_PATH}")
    else:
        pages = extract_selected_pages(PDF_PATH, SELECTED_PAGES)

        print("=== Bilan de l'extraction — Document 4 ===\n")
        print(f"{'Page':>5}  {'Caractères':>10}  {'Images':>7}  Statut")
        print("-" * 45)

        for p in pages:
            meta  = p["metadata"]
            chars = len(p["content"])
            imgs  = meta["num_images"]
            if chars == 0:
                status = "VIDE"
            elif chars < 300:
                status = "SPARSE"
            else:
                status = "OK"
            print(f"  {meta['page']:>3}  {chars:>10}  {imgs:>7}  {status}")

        total = sum(len(p["content"]) for p in pages)
        print(f"\nTotal caractères extraits : {total:,}")
        print(f"Pages exclues             : {EXCLUDED_PAGES}")
