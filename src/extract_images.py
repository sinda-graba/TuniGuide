"""
extract_images.py
-----------------
Extrait et examine les images intégrées dans un PDF.

Usage immédiat : extraire le formulaire PIR de la page 6
du document_1_tunisia_guide.pdf pour décider si un OCR est nécessaire.
"""

from pathlib import Path
import pymupdf

# Chemins du projet
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR  = BASE_DIR / "data" / "raw"
IMG_DIR  = BASE_DIR / "data" / "processed" / "images"

IMG_DIR.mkdir(parents=True, exist_ok=True)


def extract_images_from_page(pdf_path: Path, page_number: int) -> list[Path]:
    """
    Extrait toutes les images d'une page donnée (numérotation commence à 1).
    Enregistre chaque image dans data/processed/images/ et retourne la
    liste des chemins créés.
    """
    document = pymupdf.open(pdf_path)

    # pymupdf utilise un index 0-based
    page = document[page_number - 1]
    image_list = page.get_images(full=True)

    saved_paths = []

    if not image_list:
        print(f"Aucune image trouvée sur la page {page_number}.")
        document.close()
        return saved_paths

    print(f"{len(image_list)} image(s) trouvée(s) sur la page {page_number}.")

    for img_index, img_info in enumerate(image_list, start=1):
        xref = img_info[0]           # identifiant interne de l'image dans le PDF

        # Extraction de l'image sous forme de dictionnaire PyMuPDF
        base_image = document.extract_image(xref)

        image_bytes  = base_image["image"]       # contenu binaire
        image_ext    = base_image["ext"]         # format : png, jpeg, etc.
        image_width  = base_image["width"]
        image_height = base_image["height"]
        colorspace   = base_image["colorspace"]

        # Nom du fichier de sortie
        stem = Path(pdf_path).stem   # ex. document_1_tunisia_guide
        filename = f"{stem}_page{page_number}_img{img_index}.{image_ext}"
        output_path = IMG_DIR / filename

        # Écriture du fichier image
        output_path.write_bytes(image_bytes)

        print(f"  Image {img_index} enregistrée : {output_path}")
        print(f"    Format    : {image_ext.upper()}")
        print(f"    Dimensions: {image_width} x {image_height} pixels")
        print(f"    Colorspace: {colorspace}")

        saved_paths.append(output_path)

    document.close()
    return saved_paths


if __name__ == "__main__":
    pdf_path = RAW_DIR / "document_1_tunisia_guide.pdf"

    if not pdf_path.exists():
        print("Erreur : fichier PDF introuvable.")
    else:
        print("=== Extraction de l'image de la page 6 ===\n")

        paths = extract_images_from_page(pdf_path, page_number=6)

        if paths:
            print(f"\nFichier(s) créé(s) dans : {IMG_DIR}")
            print("\nProchaine étape : ouvrir le fichier image et examiner")
            print("si le formulaire PIR contient des informations textuelles")
            print("utiles pour TuniGuide (champs à remplir, instructions, etc.).")
        else:
            print("Aucune image extraite.")
