"""
extract_doc3.py
---------------
Phase B/C — Extraction du texte des pages sélectionnées du document 3.

Document : Catalogue Nature – Discover Tunisia
Source   : ONTT / Discover Tunisia
Langue   : Français
Année    : 2016

Pages sélectionnées (23 pages touristiques) :
  3, 6, 8, 10, 12, 14, 17, 18, 19, 20, 21, 22, 23,
  24, 25, 26, 27, 28, 29, 30, 31, 32, 33

Page 34 (informations ONTT) : examinée séparément.
Pages exclues : 1, 2, 4, 5, 7, 9, 11, 13, 15, 16, 35, 36
  → couvertures, titres décoratifs, carte, pages de fin
"""

from pathlib import Path
import pymupdf

BASE_DIR = Path(__file__).resolve().parent.parent
PDF_PATH = BASE_DIR / "data" / "raw" / "document_3_catalogue_nature.pdf"

# Pages touristiques retenues (numérotation PDF, commence à 1)
SELECTED_PAGES = [
    3, 6, 8, 10, 12, 14,
    17, 18, 19, 20, 21, 22, 23,
    24, 25, 26, 27, 28, 29,
    30, 31, 32, 33,
]

# Page examinée séparément
PAGE_34 = [34]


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
        # ── Extraction des 23 pages principales ──────────────────────────
        pages = extract_selected_pages(PDF_PATH, SELECTED_PAGES)

        print("=== Bilan de l'extraction — 23 pages sélectionnées ===\n")
        print(f"{'Page':>5}  {'Caractères':>10}  {'Images':>7}  Statut")
        print("-" * 45)

        for p in pages:
            meta  = p["metadata"]
            chars = len(p["content"])
            imgs  = meta["num_images"]
            if chars < 150:
                status = "PEU DE TEXTE"
            elif chars < 500:
                status = "SPARSE"
            else:
                status = "OK"
            print(f"  {meta['page']:>3}  {chars:>10}  {imgs:>7}  {status}")

        total_chars = sum(len(p["content"]) for p in pages)
        print(f"\nTotal caractères : {total_chars:,}")

        # ── Examen de la page 34 ──────────────────────────────────────────
        print("\n" + "=" * 60)
        print("  PAGE 34 — Examen séparé")
        print("=" * 60)
        p34 = extract_selected_pages(PDF_PATH, PAGE_34)
        print(p34[0]["content"])

        # ── Aperçu détaillé des pages représentatives ─────────────────────
        SAMPLE_PAGES = [3, 8, 18, 20, 28, 32]
        for pnum in SAMPLE_PAGES:
            page_data = next(
                (p for p in pages if p["metadata"]["page"] == pnum), None
            )
            if page_data:
                print("\n" + "=" * 60)
                print(f"  PAGE {pnum} — Contenu brut complet")
                print("=" * 60)
                print(page_data["content"])
