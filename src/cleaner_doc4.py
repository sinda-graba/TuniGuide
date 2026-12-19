"""
cleaner_doc4.py
---------------
Nettoyage spécifique au document 4 :
"Conseils aux voyageurs – Tunisie"
Ministère de l'Europe et des Affaires étrangères (France), 2026.

Particularités de ce document :
  - Encodage UTF-8 correct : aucune correction d'encodage nécessaire.
  - En-tête répétitif sur toutes les pages :
      "Tunisie - Ministère de l'Europe et des Affaires\nétrangères\nTunisie"
  - Pied de page répétitif sur toutes les pages (numéros de navigation).
  - Page 15 : traitement partiel — conserver uniquement les contacts utiles
    (numéros d'urgence), supprimer AFD/BAD/FMI et liens vers annuaires.
  - Page 16 : traitement partiel — conserver uniquement les adresses postales
    de l'ambassade et du consulat avec leurs dates de mise à jour ;
    supprimer liens réseaux sociaux, coordonnées GPS, liens web.
  - Page 7 : distinction claire entre règles universelles (tous visiteurs)
    et règles spécifiques aux ressortissants français.

Ce script est indépendant de cleaner.py, cleaner_doc2.py et cleaner_doc3.py.
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_doc4 import extract_selected_pages, PDF_PATH, SELECTED_PAGES

# ── En-tête répétitif ─────────────────────────────────────────────────────────
# Présent sur toutes les pages sous la forme :
#   "Tunisie - Ministère de l'Europe et des Affaires\nétrangères\nTunisie"
HEADER_PATTERN = re.compile(
    r"Tunisie\s*-\s*Minist\u00e8re de l[''\u2019]Europe et des Affaires\s*"
    r"\u00e9trang\u00e8res\s*\nTunisie\s*\n?",
    re.IGNORECASE,
)

# ── Lignes de navigation / pied de page ───────────────────────────────────────
# En bas de certaines pages apparaissent des fragments de navigation web :
#   "Accéder à l'annuaire"  ou  "Site Internet"  ou  "Page de la Tunisie"
# et des liens textuels isolés.
FOOTER_LINES = re.compile(
    r"(?m)^(Acc\u00e9der\s*\u00e0\s*l[''\u2019]annuaire|"
    r"Site\s+Internet|"
    r"Page\s+de\s+la\s+Tunisie|"
    r"La\s+Tunisie\s+et\s+le\s+FMI|"
    r"Annuaire\s+des\s+repr\u00e9sentations\s+tunisiennes\s+en\s+France)\s*$",
    re.IGNORECASE,
)

# ── Coordonnées GPS ───────────────────────────────────────────────────────────
GPS_PATTERN = re.compile(r"\d{2}\.\d{5,}\s*,\s*\d{2}\.\d{5,}\s*\n?")

# ── Liens réseaux sociaux ─────────────────────────────────────────────────────
SOCIAL_PATTERN = re.compile(
    r"(?m)^(Facebook|X|Youtube|Instagram|TikTok|La France en Tunisie"
    r"|Contacter l[''\u2019]ambassade|Contacter le consulat)\s*$"
)


def clean_page15(text: str) -> str:
    """
    Page 15 : conserver uniquement la section 'Contacts utiles'
    (numéros d'urgence tunisiens). Supprimer AFD, BAD, FMI et liens.
    """
    # Trouver le début de la section "Contacts utiles"
    marker = "Contacts utiles"
    idx = text.find(marker)
    if idx == -1:
        # Fallback : chercher "Police secours"
        idx = text.find("Police secours")

    if idx != -1:
        kept = text[idx:].strip()
    else:
        kept = text  # garder tout si marqueur introuvable

    # Supprimer les lignes de navigation/annuaire
    kept = FOOTER_LINES.sub("", kept)
    kept = re.sub(r"\n{3,}", "\n\n", kept)
    return kept.strip()


def clean_page16(text: str) -> str:
    """
    Page 16 : conserver uniquement les adresses postales de l'ambassade
    et du consulat général, avec leurs dates de mise à jour.
    Supprimer les liens réseaux sociaux, GPS et liens web.
    """
    # Supprimer coordonnées GPS
    text = GPS_PATTERN.sub("", text)
    # Supprimer liens réseaux sociaux et liens web
    text = SOCIAL_PATTERN.sub("", text)
    # Supprimer "Accéder à l'annuaire" et similaires
    text = FOOTER_LINES.sub("", text)
    # Supprimer la ligne isolée "Liens utiles"
    text = re.sub(r"(?m)^Liens utiles\s*$", "", text)
    # Réduire les lignes vides excessives
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def clean_doc4_text(text: str, page_number: int = 0) -> str:
    """
    Pipeline de nettoyage général + traitements spéciaux par page.

    Opérations communes :
      1. Suppression de l'en-tête répétitif.
      2. Suppression des pieds de page / liens de navigation.
      3. Suppression des espaces multiples.
      4. Réduction des lignes vides consécutives.
      5. Nettoyage des espaces en début/fin de ligne.

    Traitements spéciaux :
      - Page 15 : extraction section "Contacts utiles" uniquement.
      - Page 16 : suppression liens, GPS, réseaux sociaux.
    """
    if page_number == 15:
        text = clean_page15(text)
        # Appliquer aussi le nettoyage général sur le résidu
    elif page_number == 16:
        text = clean_page16(text)

    # 1. En-tête répétitif
    text = HEADER_PATTERN.sub("", text)

    # 2. Lignes de navigation
    text = FOOTER_LINES.sub("", text)

    # 3. Espaces multiples en milieu de ligne
    text = re.sub(r"[ \t]{2,}", " ", text)

    # 4. Lignes vides consécutives (3+ → 2)
    text = re.sub(r"\n{3,}", "\n\n", text)

    # 5. Nettoyage par ligne
    lines = [line.strip() for line in text.split("\n")]
    text  = "\n".join(lines)

    return text.strip()


def clean_doc4_pages(pages: list[dict]) -> list[dict]:
    """
    Applique clean_doc4_text() sur chaque page.
    Conserve le texte original dans 'raw_content'.
    """
    cleaned = []
    for page in pages:
        raw         = page["content"]
        meta        = page["metadata"]
        page_number = meta["page"]

        cleaned.append({
            "content":     clean_doc4_text(raw, page_number),
            "raw_content": raw,
            "metadata":    meta,
        })
    return cleaned


# ── Vérification ──────────────────────────────────────────────────────────────
if __name__ == "__main__":

    pages         = extract_selected_pages(PDF_PATH, SELECTED_PAGES)
    cleaned_pages = clean_doc4_pages(pages)

    # Bilan chiffré
    print("=== Bilan du nettoyage — Document 4 ===\n")
    print(f"{'Page':<6} {'Avant':>6} {'Après':>6} {'Diff':>6}")
    print("-" * 32)
    for page in cleaned_pages:
        meta   = page["metadata"]
        before = len(page["raw_content"])
        after  = len(page["content"])
        diff   = after - before
        print(f"  {meta['page']:<4} {before:>6} {after:>6} {diff:>+6}")

    # Aperçu des pages clés
    KEY_PAGES = [1, 7, 15, 16]
    for pnum in KEY_PAGES:
        pd = next((p for p in cleaned_pages if p["metadata"]["page"] == pnum), None)
        if pd:
            print(f"\n{'=' * 60}")
            print(f"  PAGE {pnum} NETTOYÉE")
            print(f"{'=' * 60}")
            print(pd["content"])

    # Vérifications de contenu
    print(f"\n{'=' * 60}")
    print("  VÉRIFICATIONS")
    print(f"{'=' * 60}")

    checks = [
        # (page, valeur_attendue, description)
        (1,  "10 septembre 2026",         "Date alerte Vigipirate — page 1"),
        (1,  "01 décembre 2026",           "Date mise à jour sécurité — page 1"),
        (4,  "13/03/2026",                 "Date zones vigilance — page 4"),
        (4,  "formellement déconseillées", "Zones rouges — page 4"),
        (5,  "Bardo",                      "Attentat Bardo mentionné — page 5"),
        (7,  "tous les visiteurs",         "Règle universelle passeport — page 7"),
        (7,  "ressortissants français",    "Règle spécifique Français — page 7"),
        (7,  "1er janvier 2025",           "Date entrée en vigueur — page 7"),
        (9,  "Hépatite A",                 "Vaccination — page 9"),
        (12, "accident",                   "Transports — page 12"),
        (15, "197",                        "Police secours numéro — page 15"),
        (15, "190",                        "SAMU — page 15"),
        (16, "place de l'Indépendance",    "Adresse ambassade — page 16"),
        (16, "04 décembre 2026",           "Date ambassade — page 16"),
        # Vérifications négatives : contenu exclu
    ]

    all_ok = True
    for pnum, value, desc in checks:
        pd = next((p for p in cleaned_pages if p["metadata"]["page"] == pnum), None)
        content_norm = pd["content"].replace("\n", " ") if pd else ""
        found = value.lower() in content_norm.lower()
        status = "OK  " if found else "MISS"
        if not found:
            all_ok = False
        print(f"  {status} : {desc}")

    # Vérifications négatives (contenu exclu)
    neg_checks = [
        (15, "Agence française de développement", "AFD absent page 15"),
        (16, "Facebook",                           "Facebook absent page 16"),
        (16, "36.799",                             "Coordonnées GPS absentes page 16"),
    ]
    for pnum, value, desc in neg_checks:
        pd = next((p for p in cleaned_pages if p["metadata"]["page"] == pnum), None)
        content = pd["content"] if pd else ""
        absent = value not in content
        status = "OK  " if absent else "WARN"
        if not absent:
            all_ok = False
        print(f"  {status} : {desc}")

    if all_ok:
        print("\n  Toutes les vérifications sont passées.")
    else:
        print("\n  Certaines vérifications ont échoué.")
