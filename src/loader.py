"""
loader.py
---------
Extrait le texte de chaque page d'un PDF avec PyMuPDF.

Pour les pages dont le contenu est une image (ex. formulaires scannés),
une note descriptive manuelle peut être injectée via PAGE_NOTES afin
que ces pages restent exploitables dans le pipeline RAG.
"""

from pathlib import Path
import pymupdf

# Chemins du projet
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "raw"

# Seuil en dessous duquel une page est considérée comme "pauvre en texte"
MIN_CHARS = 200

# Notes manuelles pour les pages dont le contenu est une image.
# Clé   : (nom_du_fichier, numéro_de_page)
# Valeur : texte descriptif qui remplacera le contenu quasi-vide.
PAGE_NOTES = {
    ("document_1_tunisia_guide.pdf", 6): (
        "Page 6 contains a Property Irregularity Report (PIR) form issued by "
        "Nesma Airlines, to be used for checked baggage issues. "
        "The form is blank (no data filled in) and serves as an example. "
        "It includes the following fields: passenger name and address, "
        "bag tag numbers, carrier and flight details, routing codes, "
        "bag colour and distinctive markings (up to 5 entries), "
        "damage information with diagrams (Minor/Major/Complete, "
        "Good/Fair/Poor condition), permanent and temporary passenger address, "
        "permanent and temporary phone numbers, local delivery instructions, "
        "free-text field, additional elements (passenger title, number of "
        "passengers, language, passport number, ticket number, PNR locator, "
        "frequent flyer ID, weight of missing pieces, reason for loss, "
        "fault station, agent), insurance information, combination lock code, "
        "overnight kit, cash advance paid, and signature lines for both the "
        "agent and the passenger. "
        "The form concludes with the disclaimer: "
        "'This report does not involve any acknowledgement of liability.'"
    ),
}


def extract_pdf(pdf_path: Path) -> list[dict]:
    """
    Extrait le texte de chaque page d'un PDF.

    Pour les pages dont le texte extrait est inférieur à MIN_CHARS caractères,
    vérifie si une note manuelle est disponible dans PAGE_NOTES et l'utilise
    à la place. La métadonnée 'content_type' indique l'origine du contenu :
      - 'extracted'    : texte extrait normalement par PyMuPDF
      - 'manual_note'  : note descriptive rédigée manuellement
    """
    pages = []
    filename = Path(pdf_path).name
    document = pymupdf.open(pdf_path)

    for page_number, page in enumerate(document, start=1):
        text = page.get_text("text").strip()

        key = (filename, page_number)

        if len(text) < MIN_CHARS and key in PAGE_NOTES:
            content = PAGE_NOTES[key]
            content_type = "manual_note"
        else:
            content = text
            content_type = "extracted"

        pages.append({
            "content": content,
            "metadata": {
                "source": filename,
                "page": page_number,
                "content_type": content_type,
            }
        })

    document.close()
    return pages


if __name__ == "__main__":
    pdf_path = DATA_DIR / "document_1_tunisia_guide.pdf"

    if not pdf_path.exists():
        print("Erreur : fichier PDF introuvable.")
    else:
        pages = extract_pdf(pdf_path)

        print(f"Nombre de pages extraites : {len(pages)}\n")
        print("--- Vérification page par page ---")

        for page in pages:
            meta = page["metadata"]
            chars = len(page["content"])
            ctype = meta["content_type"]
            flag = " <- NOTE MANUELLE" if ctype == "manual_note" else ""
            print(f"  Page {meta['page']:>2} : {chars:>4} caractères  [{ctype}]{flag}")

        print("\n--- Contenu de la page 6 ---")
        print(pages[5]["content"])
        print(f"\nType : {pages[5]['metadata']['content_type']}")
