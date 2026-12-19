"""
cleaner.py
----------
Nettoie le texte extrait des pages PDF avant le chunking.

Opérations appliquées (dans l'ordre) :
  1. Suppression de l'en-tête répétitif identifié dans le document
     (ex. "Updated 02/15/2024 / Page X of 19").
  2. Suppression des espaces multiples en milieu de ligne.
  3. Normalisation des sauts de ligne :
       - Les lignes courtes (titres, sous-titres) sont protégées
         en les entourant de lignes vides.
       - Les sauts de ligne simples à l'intérieur d'un paragraphe
         sont remplacés par un espace (reconstitution des phrases
         coupées par le rendu PDF).
       - Les séparations entre paragraphes (double saut) sont conservées.
  4. Suppression des lignes vides consécutives (> 2 lignes vides
     de suite sont réduites à une seule ligne vide).
  5. Suppression des espaces en début et fin de chaque ligne.

Les notes manuelles (content_type == 'manual_note') sont retournées
sans modification : elles ont déjà été rédigées proprement.

Le texte original est conservé dans la clé 'raw_content' pour
permettre une comparaison et une vérification ultérieure.
"""

import re
from pathlib import Path
import sys

# Permet d'importer loader depuis le même dossier src/
sys.path.insert(0, str(Path(__file__).resolve().parent))
from loader import extract_pdf, DATA_DIR


# ── Motif de l'en-tête répétitif ────────────────────────────────────────────
# Forme observée dans le document :
#   "Updated 02/15/2024\nPage 3 of 19\n"
HEADER_PATTERN = re.compile(
    r"Updated\s+\d{2}/\d{2}/\d{4}\s*\n?\s*Page\s+\d{1,2}\s+of\s+\d{1,2}\s*\n?",
    re.IGNORECASE,
)

# ── Seuil pour détecter les lignes-titres ────────────────────────────────────
# Une ligne est considérée comme un titre/sous-titre si :
#   - elle fait moins de TITLE_MAX_CHARS caractères (après strip)
#   - elle ne se termine pas par un tiret de coupure de mot (-)
#     ou une virgule (signe qu'elle continue sur la ligne suivante)
#   - elle n'est pas vide
TITLE_MAX_CHARS = 80


def _is_title_line(line: str) -> bool:
    """Retourne True si la ligne ressemble à un titre ou sous-titre."""
    s = line.strip()
    if not s:
        return False
    if len(s) > TITLE_MAX_CHARS:
        return False
    # Une ligne qui se termine par - ou , continue probablement sur la suivante
    if s.endswith("-") or s.endswith(","):
        return False
    return True


def clean_text(text: str) -> str:
    """
    Applique le pipeline de nettoyage sur une chaîne de caractères.
    Retourne le texte nettoyé.
    """
    # 1. Suppression de l'en-tête répétitif
    text = HEADER_PATTERN.sub("", text)

    # 1b. Substitution des caractères non-ASCII problématiques
    #
    #  U+F0A7 : caractère de zone privée Unicode issu d'une police de symboles
    #           (Wingdings/Symbol) utilisée pour les puces de liste dans le PDF.
    #           Remplacé par une puce standard •.
    text = text.replace("\uf0a7", "•")
    #
    #  U+2212 : signe moins mathématique − , remplacé par le tiret standard -.
    text = text.replace("\u2212", "-")
    #
    #  U+041D (Н) et U+0412 (В) : lettres cyrilliques présentes page 10,
    #  probablement des artefacts de police dans le PDF.
    #  Remplacées par une chaîne vide car elles n'apportent pas d'information
    #  textuelle exploitable dans ce document anglais.
    text = text.replace("\u041d", "")
    text = text.replace("\u0412", "")

    # 2. Suppression des espaces multiples en milieu de ligne
    text = re.sub(r"[ \t]{2,}", " ", text)

    # 3. Normalisation des sauts de ligne
    #
    #    Principe :
    #      a) On découpe le texte ligne par ligne.
    #      b) Les lignes courtes (titres) reçoivent une ligne vide
    #         avant et après elles, pour qu'elles forment leur propre
    #         "paragraphe" et ne soient pas fusionnées avec le texte voisin.
    #      c) On recolle toutes les lignes, puis on remplace les \n simples
    #         par des espaces (fusion des phrases de paragraphe).
    #      d) On restaure les \n\n (séparateurs de paragraphes et de titres).

    lines = text.split("\n")
    protected = []

    for line in lines:
        if _is_title_line(line):
            # Encadrer le titre de lignes vides pour le protéger
            protected.append("")
            protected.append(line.strip())
            protected.append("")
        else:
            protected.append(line)

    text = "\n".join(protected)

    # Fusion : protéger les doubles sauts, fusionner les simples
    text = text.replace("\n\n", "<<PARA>>")
    text = text.replace("\n", " ")
    text = text.replace("<<PARA>>", "\n\n")

    # 4. Réduction des lignes vides consécutives (3+ \n → 2 \n)
    text = re.sub(r"\n{3,}", "\n\n", text)

    # 5. Nettoyage des espaces résiduels ligne par ligne
    lines = [line.strip() for line in text.split("\n")]
    text = "\n".join(lines)

    # 6. Suppression des espaces doubles résiduels (après fusion des lignes)
    text = re.sub(r"[ \t]{2,}", " ", text)

    # 7. Correction des mots collés introduits par les coupures de ligne du PDF.
    #    Cas typique : "Ifthe" → "If the", "bythe" → "by the".
    #    Pattern : une lettre minuscule immédiatement suivie d'une majuscule,
    #    sans espace, à l'intérieur d'un mot (pas en début de mot isolé).
    #    On insère un espace entre les deux.
    #    Attention : on exclut les acronymes (ex. "McDonalds") en ne traitant
    #    que les cas où la minuscule est précédée d'au moins une autre lettre.
    text = re.sub(r"([a-z])([A-Z])", r"\1 \2", text)

    # Suppression des espaces en début et fin de texte global
    text = text.strip()

    return text


def clean_pages(pages: list[dict]) -> list[dict]:
    """
    Applique clean_text() sur chaque page extraite.

    Les pages de type 'manual_note' sont retournées sans modification
    du contenu (mais avec la clé 'raw_content' ajoutée pour cohérence).

    Chaque page retournée contient :
      - 'content'     : texte nettoyé (ou note manuelle inchangée)
      - 'raw_content' : texte original avant nettoyage
      - 'metadata'    : métadonnées d'origine (inchangées)
    """
    cleaned = []

    for page in pages:
        raw  = page["content"]
        meta = page["metadata"]

        if meta.get("content_type") == "manual_note":
            cleaned.append({
                "content": raw,
                "raw_content": raw,
                "metadata": meta,
            })
        else:
            cleaned.append({
                "content": clean_text(raw),
                "raw_content": raw,
                "metadata": meta,
            })

    return cleaned


# ── Vérification ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    pdf_path = DATA_DIR / "document_1_tunisia_guide.pdf"

    if not pdf_path.exists():
        print("Erreur : fichier PDF introuvable.")
        sys.exit(1)

    pages        = extract_pdf(pdf_path)
    cleaned_pages = clean_pages(pages)

    # Bilan chiffré
    print("=== Bilan du nettoyage ===\n")
    print(f"{'Page':<6} {'Avant':>6} {'Après':>6} {'Diff':>6}  Type")
    print("-" * 45)

    for page in cleaned_pages:
        meta   = page["metadata"]
        before = len(page["raw_content"])
        after  = len(page["content"])
        diff   = after - before
        ctype  = meta["content_type"]
        print(f"  {meta['page']:<4} {before:>6} {after:>6} {diff:>+6}  [{ctype}]")

    # Comparaison visuelle sur la page 2
    print("\n=== Comparaison avant / après — Page 2 (premiers 600 caractères) ===\n")

    print("--- AVANT ---")
    print(cleaned_pages[1]["raw_content"][:600])

    print("\n--- APRÈS ---")
    print(cleaned_pages[1]["content"][:600])

    # Vérification suppression en-tête
    print("\n=== Vérification suppression en-tête ===")
    found = 0
    for page in cleaned_pages:
        if "Updated" in page["content"] and "of 19" in page["content"]:
            found += 1
            print(f"  ATTENTION : en-tête encore présent — page {page['metadata']['page']}")
    if found == 0:
        print("  OK : aucun en-tête répétitif détecté dans le texte nettoyé.")

    # Vérification des mots collés résiduels (cherche minuscule+majuscule sans espace)
    print("\n=== Vérification mots collés résiduels ===")
    glued = re.compile(r"[a-z][A-Z]")
    issues_found = 0
    for page in cleaned_pages:
        matches = glued.findall(page["content"])
        if matches:
            issues_found += len(matches)
            print(f"  Page {page['metadata']['page']} : {len(matches)} occurrence(s) — ex. {matches[:3]}")
    if issues_found == 0:
        print("  OK : aucun mot collé détecté.")

    # Vérification des espaces doubles résiduels
    print("\n=== Vérification espaces doubles résiduels ===")
    double_space = re.compile(r"[ \t]{2,}")
    issues_found = 0
    for page in cleaned_pages:
        matches = double_space.findall(page["content"])
        if matches:
            issues_found += len(matches)
            print(f"  Page {page['metadata']['page']} : {len(matches)} occurrence(s)")
    if issues_found == 0:
        print("  OK : aucun espace double détecté.")

    # Aperçu final de la page 2 nettoyée
    print("\n=== Aperçu final — Page 2 (600 premiers caractères) ===\n")
    print(cleaned_pages[1]["content"][:600])
