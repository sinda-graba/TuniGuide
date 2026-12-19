"""
extract_doc2.py
---------------
Étape D — Extraction du contenu textuel des 4 pages sélectionnées
du document 2 : document_2_tourisme_chiffres.pdf

Pages retenues :
  - Page  5 : Répartition de la capacité hôtelière par catégorie et région
  - Page  7 : Arrivées aux frontières des non-résidents par nationalité
  - Page 14 : Durée de séjour hôtelier par région
  - Page 21 : Entrées des visiteurs aux sites et musées

Affiche le contenu brut complet de chaque page pour vérification
avant nettoyage.
"""

from pathlib import Path
import pymupdf

BASE_DIR = Path(__file__).resolve().parent.parent
PDF_PATH = BASE_DIR / "data" / "raw" / "document_2_tourisme_chiffres.pdf"

# Pages sélectionnées (numérotation PDF, commence à 1)
SELECTED_PAGES = [5, 7, 14, 21]


def extract_selected_pages(pdf_path: Path, page_numbers: list[int]) -> list[dict]:
    """
    Extrait le texte des pages sélectionnées uniquement.
    Retourne une liste de dicts avec content et metadata.
    """
    pages = []
    document = pymupdf.open(pdf_path)
    filename = pdf_path.name

    for page_number in page_numbers:
        page = document[page_number - 1]
        text = page.get_text("text").strip()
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
    print(f"Extraction des pages {SELECTED_PAGES}\n")

    pages = extract_selected_pages(PDF_PATH, SELECTED_PAGES)

    for page in pages:
        meta  = page["metadata"]
        text  = page["content"]
        chars = len(text)

        print("=" * 65)
        print(f"  PAGE {meta['page']}  |  {chars} caractères  "
              f"|  {meta['num_images']} image(s)")
        print("=" * 65)
        print(text)
        print()

    # Vérification rapide
    print("=" * 65)
    print("  VÉRIFICATION")
    print("=" * 65)
    for page in pages:
        meta  = page["metadata"]
        chars = len(page["content"])
        ok    = "OK" if chars > 200 else "CONTENU INSUFFISANT"
        print(f"  Page {meta['page']:>2} : {chars:>5} caracteres  {ok}")
