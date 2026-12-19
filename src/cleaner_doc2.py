"""
cleaner_doc2.py
---------------
Nettoyage spécifique au document 2 :
"Le tourisme tunisien en chiffres - Extrait 2023" (ONTT)

Problèmes traités :
  1. Correction des caractères mal encodés (police WinAnsi non standard).
  2. Suppression du numéro de page interne (première ligne de chaque page).
  3. Suppression de l'en-tête répétitif "EXTRAIT TOURISME EN CHIFFRES 2023".
  4. Suppression des légendes de graphiques (labels d'axes numériques
     et listes de noms répétés en fin de page).
  5. Normalisation des espaces et retours à la ligne.
  6. Préservation des valeurs numériques, noms géographiques et unités.

Ce script est indépendant de cleaner.py (document 1) afin de ne pas
altérer le traitement existant.
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_doc2 import extract_selected_pages, PDF_PATH, SELECTED_PAGES

# ── Table de correction des caractères mal encodés ───────────────────────────
# Chaque entrée : (caractère_erroné, caractère_correct)
# Ordre important : traiter les séquences avant les caractères isolés.
CHAR_FIXES = [
    # Séquences de 2+ caractères d'abord
    ("Ã‡",  "Ç"),
    ("Ãƒ",  "Ã"),
    ("Ã‰",  "É"),
    ("Ã ",  "À"),
    ("Ã¢",  "â"),
    ("Ã©",  "é"),
    ("Ã¨",  "è"),
    ("Ã¯",  "ï"),
    ("Ã´",  "ô"),
    ("Ã»",  "û"),
    ("Ã§",  "ç"),
    ("Å\u0093",  "œ"),
    # Caractères isolés mal encodés observés dans ce document
    ("\uf0a7", "•"),   # puce Wingdings (même correction que doc 1)
    ("\xa0",   " "),   # espace insécable → espace normal
    ("á",      " "),   # espace insécable mal décodé
    ("Þ",      "è"),   # è mal encodé (dans "caractères")
    ("Ú",      "é"),   # é mal encodé (dans "Musée", "unité")
    ("È",      "Ô"),   # Ô mal encodé (dans "CÔTES")
    ("Ã",      "Ç"),   # Ç mal encodé (dans "FRANÇAIS" → "FRANÇAIS")
    ("þ",      "ç"),   # ç mal encodé (dans "Français")
    ("¯",      "î"),   # î mal encodé (dans "Gîtes")
    ("Æ",      "'"),   # apostrophe mal encodée (dans "D'ÉTABLISSEMENTS")
    ("ã",      "à"),   # à mal encodé
    ("ê",      "ê"),   # ê (peut être correct selon contexte)
    # Corrections lexicales résiduelles après substitution des caractères
    ("FRAN\u00c7AIS", "FRANÇAIS"),
    ("ETABLISSEMENTS", "ÉTABLISSEMENTS"),
]

# ── Motif de l'en-tête répétitif ─────────────────────────────────────────────
# Forme : "4\nEXTRAIT TOURISME EN CHIFFRES 2023\n"
# Le numéro varie selon la page doc (pas la page PDF).
HEADER_PATTERN = re.compile(
    r"^\d{1,2}\s*\n\s*EXTRAIT TOURISME EN CHIFFRES 2023\s*\n",
    re.MULTILINE,
)

# ── Motif des légendes de graphiques ─────────────────────────────────────────
# En fin de page 7 : "ARRIVEES AUX FRONTIERES\nFrançais\nAllemands\n..."
# suivi de nombres d'axe comme "500000\n0\n1000000\n..."
# En fin de page 14 : "DUREE DE SEJOUR PAR REGION\nJours\n0\n1\n2\n..."
# suivi des noms de régions répétés.
# On supprime tout ce qui suit ces marqueurs de début de légende.
LEGEND_MARKERS = [
    r"ARRIVEES AUX FRONTIERES\s*\n.*",          # graphique page 7
    r"DUREE DE SEJOUR PAR REGION\s*\n.*",       # graphique page 14
]
LEGEND_PATTERN = re.compile(
    "|".join(LEGEND_MARKERS),
    re.DOTALL | re.IGNORECASE,
)


def fix_encoding(text: str) -> str:
    """Corrige les caractères mal encodés."""
    for wrong, correct in CHAR_FIXES:
        text = text.replace(wrong, correct)
    return text


def clean_doc2_text(text: str) -> str:
    """
    Applique le pipeline de nettoyage complet sur une page du document 2.
    """
    # 1. Correction des caractères mal encodés
    text = fix_encoding(text)

    # 2. Suppression de l'en-tête répétitif et du numéro de page interne
    text = HEADER_PATTERN.sub("", text)

    # 3. Suppression des légendes de graphiques
    text = LEGEND_PATTERN.sub("", text)

    # 3b. Suppression du résidu d'axe temporel en fin de page 14
    #     Après suppression du graphique, il reste "2021\n2022\n2023"
    #     comme dernières lignes. On le retire proprement.
    text = re.sub(r"\n2021\n2022\n2023\s*$", "", text.rstrip())

    # 4. Suppression des espaces multiples
    text = re.sub(r"[ \t]{2,}", " ", text)

    # 5. Réduction des lignes vides consécutives (3+ → 2)
    text = re.sub(r"\n{3,}", "\n\n", text)

    # 6. Nettoyage des espaces en début/fin de chaque ligne
    lines = [line.strip() for line in text.split("\n")]
    text = "\n".join(lines)

    # 7. Suppression des espaces en début et fin du texte global
    text = text.strip()

    return text


def clean_doc2_pages(pages: list[dict]) -> list[dict]:
    """
    Applique clean_doc2_text() sur chaque page.
    Conserve le texte original dans 'raw_content'.
    """
    cleaned = []
    for page in pages:
        raw  = page["content"]
        meta = page["metadata"]
        cleaned.append({
            "content":     clean_doc2_text(raw),
            "raw_content": raw,
            "metadata":    meta,
        })
    return cleaned


# ── Vérification ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    pages         = extract_selected_pages(PDF_PATH, SELECTED_PAGES)
    cleaned_pages = clean_doc2_pages(pages)

    # Bilan chiffré
    print("=== Bilan du nettoyage ===\n")
    print(f"{'Page':<6} {'Avant':>6} {'Apres':>6} {'Diff':>6}")
    print("-" * 30)
    for page in cleaned_pages:
        meta   = page["metadata"]
        before = len(page["raw_content"])
        after  = len(page["content"])
        diff   = after - before
        print(f"  {meta['page']:<4} {before:>6} {after:>6} {diff:>+6}")

    # Affichage du contenu nettoyé de chaque page
    for page in cleaned_pages:
        meta = page["metadata"]
        print(f"\n{'=' * 65}")
        print(f"  PAGE {meta['page']} NETTOYEE")
        print(f"{'=' * 65}")
        print(page["content"])
