"""
cleaner_doc3.py
---------------
Nettoyage spécifique au document 3 :
"Catalogue Nature – Discover Tunisia" (ONTT, 2016)

Problèmes traités :
  1. Suppression du slogan répétitif "inspiring tunisiA"
  2. Suppression des numéros de pagination visuels (ex. "17\n17\n16\n17")
  3. Suppression des légendes de photos numérotées
     (ex. "1 Poteries de Sejnane.\n2 Les cigognes à Sejnane.")
  4. Suppression des noms de ville isolés (repères visuels de carte)
  5. Suppression des titres de section répétés en fin de page
     (ex. "Un lac de barrage", "Savane à acacias") — déjà présents dans le texte
  6. Normalisation des espaces et retours à la ligne
  7. Traitement spécial de la page 34 : extraction des seules informations
     générales (superficie, littoral, etc.), exclusion des coordonnées ONTT
     et du taux de change daté de 2016

Ce script est indépendant de cleaner.py et cleaner_doc2.py.
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_doc3 import extract_selected_pages, PDF_PATH, SELECTED_PAGES

# ── Noms de villes isolés (repères visuels de carte dans le PDF) ──────────────
# Ces noms apparaissent seuls sur une ligne, sans contexte textuel.
# Ils proviennent des encarts géographiques du catalogue.
ISOLATED_CITY_NAMES = {
    "Tabarka", "tabarka",
    "bizerte", "Bizerte",
    "sfax", "Sfax",
    "Gafsa", "gafsa",
    "tozeur", "Tozeur",
    "douz", "Douz",
    "tataouine", "Tataouine",
    "Hammamet", "hammamet",
    "kairouan", "Kairouan",
}

# ── Titres visuels répétés — légendes d'illustration ─────────────────────────
# Ces courtes phrases apparaissent comme captions d'images en début ou fin
# de page. Elles sont soit déjà présentes dans le corps du texte, soit
# ne constituent pas d'information textuelle exploitable.
VISUAL_CAPTIONS = [
    r"Un lac de barrage",
    r"Un lac de\s+barrage",
    r"Savane à\s*acacias",
    r"Oiseaux\s+migrateurs à\s+l['']orée de la\s+palmeraie",
    r"Oiseaux\s+migrateurs",
    r"Le mont\s+Ichkeul",
    r"Parc National d['']Ichkeul",
    r"Parc National de\s+\w+",
    r"Sejnane\.",
]

# Pattern qui supprime ces captions où qu'elles se trouvent
# (début de ligne, fin de texte, ou ligne isolée en fin de page)
VISUAL_CAPTIONS_PATTERN = re.compile(
    r"(?m)^(" + "|".join(VISUAL_CAPTIONS) + r")\s*$",
    re.IGNORECASE,
)

# ── Bloc d'informations générales à extraire de la page 34 ───────────────────
# On conserve uniquement les rubriques géographiques/pratiques non datées.
# On exclut : taux de change (daté 2016), coordonnées ONTT, crédits photo.
PAGE34_KEPT_SECTIONS = [
    "Superficie", "Littoral", "Climat", "Population",
    "Langue officielle", "Zone horaire", "Capitale",
    "Villes principales", "Religion", "Langue",
    "Fête nationale", "Monnaie",
    "Cartes de crédit", "Téléphone", "Aéroports internationaux",
    "Compagnies aériennes",
]

# Rubrique à exclure explicitement (taux de change daté)
PAGE34_EXCLUDED = ["Change"]


def clean_page34(text: str) -> str:
    """
    Extrait uniquement les informations générales de la page 34.
    Exclut les coordonnées des représentations ONTT et le taux de change.
    """
    lines  = text.split("\n")
    result = ["Informations générales sur la Tunisie (source : ONTT, 2016)\n"]

    i = 0
    current_section = None
    section_lines   = []
    in_kept_section = False
    in_excluded     = False
    # Les coordonnées ONTT commencent après "Compagnies aériennes"
    in_ontt_coords  = False

    while i < len(lines):
        line = lines[i].strip()

        # Détecter le début des coordonnées ONTT
        if "FRANCE" in line and "PARIS" in line:
            in_ontt_coords = True

        if in_ontt_coords:
            i += 1
            continue

        # Détecter une rubrique exclue
        if any(line.startswith(excl) for excl in PAGE34_EXCLUDED):
            # Sauvegarder la section précédente avant de l'exclure
            if current_section and section_lines:
                result.append(f"{current_section} : {' '.join(section_lines)}")
                current_section = None
                section_lines   = []
            in_excluded     = True
            in_kept_section = False
            i += 1
            continue

        # Détecter une rubrique conservée
        matched_section = None
        for section in PAGE34_KEPT_SECTIONS:
            if line.startswith(section):
                matched_section = section
                break

        if matched_section:
            # Sauvegarder la section précédente
            if current_section and section_lines:
                result.append(f"{current_section} : {' '.join(section_lines)}")

            current_section = matched_section
            # La valeur peut être sur la même ligne ou les suivantes
            remainder = line[len(matched_section):].strip().lstrip(":").strip()
            section_lines   = [remainder] if remainder else []
            in_kept_section = True
            in_excluded     = False
            i += 1
            continue

        if in_kept_section and not in_excluded:
            # Continuer à collecter les lignes de la rubrique courante
            if line and not any(line.startswith(s) for s in PAGE34_KEPT_SECTIONS):
                section_lines.append(line)

        i += 1

    # Sauvegarder la dernière section
    if current_section and section_lines:
        result.append(f"{current_section} : {' '.join(section_lines)}")

    final_text = "\n".join(result).strip()

    # Supprimer les emails et URLs des valeurs (datés de 2016, potentiellement obsolètes)
    # On conserve les noms des compagnies mais on retire les coordonnées électroniques.
    final_text = re.sub(r"\S+@\S+\.\S+", "", final_text)          # emails
    final_text = re.sub(r"www\.\S+", "", final_text)               # URLs www.
    final_text = re.sub(r"http\S+", "", final_text)                # URLs http
    final_text = re.sub(r"[ \t]{2,}", " ", final_text)             # espaces multiples résiduels
    final_text = re.sub(r"\n{3,}", "\n\n", final_text)             # lignes vides

    return final_text.strip()


def clean_doc3_text(text: str, page_number: int = 0) -> str:
    """
    Applique le pipeline de nettoyage sur une page du document 3.
    La page 34 est traitée séparément via clean_page34().
    """
    if page_number == 34:
        return clean_page34(text)

    # 1. Suppression du slogan "inspiring tunisiA" (variantes casse)
    text = re.sub(r"inspiring\s+tunisi[aA]\b", "", text, flags=re.IGNORECASE)

    # 2. Suppression des numéros de pagination visuels.
    #    Forme observée : "17\n17\n16\n17" ou "21\n21" en début de page.
    #    On supprime les séquences de 2 à 4 nombres identiques ou consécutifs
    #    isolés sur leurs propres lignes en début de texte.
    text = re.sub(
        r"^(\d{1,2}\n){2,4}",
        "",
        text.strip(),
        flags=re.MULTILINE,
    )

    # 3. Suppression des légendes de photos numérotées.
    #    Les légendes peuvent être sur une ou plusieurs lignes courtes.
    #    On reconstitue d'abord les légendes multi-lignes en joignant
    #    les lignes courtes (< 45 car.) qui suivent un numéro seul ou
    #    un numéro suivi d'une description incomplète (sans point final).
    lines_tmp = text.split("\n")
    merged    = []
    i_m       = 0
    while i_m < len(lines_tmp):
        line = lines_tmp[i_m]
        # Détecter une légende qui commence par "N " ou juste "N" seul
        if re.match(r"^[1-9]\s+", line) and len(line) < 60:
            # Collecter les lignes suivantes courtes sans ponctuation finale
            full_legend = line
            j = i_m + 1
            while j < len(lines_tmp):
                next_line = lines_tmp[j]
                if (next_line and len(next_line) < 45
                        and not re.match(r"^[1-9]\s+", next_line)
                        and not re.match(r"^[A-Z][a-z].*\.$", next_line)
                        and not full_legend.endswith(".")):
                    full_legend += " " + next_line
                    j += 1
                else:
                    break
            merged.append(full_legend)
            i_m = j
        else:
            merged.append(line)
            i_m += 1

    text = "\n".join(merged)

    # Supprimer les légendes reconstituées (une ligne, commence par chiffre)
    text = re.sub(
        r"(?m)^[1-9]\s+[A-ZÀ-Ÿa-zà-ÿ'\"][^\n]{0,80}\.?\n?",
        "",
        text,
    )

    # 4. Suppression des noms de ville isolés (sur une ligne seule).
    for city in ISOLATED_CITY_NAMES:
        text = re.sub(
            rf"(?m)^{re.escape(city)}\s*$",
            "",
            text,
        )

    # 5. Suppression des légendes visuelles résiduelles (lignes isolées)
    text = VISUAL_CAPTIONS_PATTERN.sub("", text)

    # 5b. Suppression du résidu "Ichkeul." seul sur une ligne en début de page
    #     (résidu de la légende "1 Le mont Ichkeul." après suppression du numéro)
    #     On cible uniquement une occurrence de "Ichkeul." sur une ligne seule,
    #     sans supprimer "Ichkeul" quand il est au milieu d'une phrase.
    text = re.sub(r"(?m)^Ichkeul\.\s*$", "", text)

    # 6. Suppression des espaces multiples
    text = re.sub(r"[ \t]{2,}", " ", text)

    # 7. Réduction des lignes vides consécutives (3+ → 2)
    text = re.sub(r"\n{3,}", "\n\n", text)

    # 8. Nettoyage des espaces en début/fin de chaque ligne
    lines = [line.strip() for line in text.split("\n")]
    text  = "\n".join(lines)

    # 9. Suppression des lignes vides résiduelles en début et fin
    text = text.strip()

    return text


def clean_doc3_pages(pages: list[dict]) -> list[dict]:
    """
    Applique clean_doc3_text() sur chaque page.
    Conserve le texte original dans 'raw_content'.
    """
    cleaned = []
    for page in pages:
        raw         = page["content"]
        meta        = page["metadata"]
        page_number = meta["page"]

        cleaned.append({
            "content":     clean_doc3_text(raw, page_number),
            "raw_content": raw,
            "metadata":    meta,
        })
    return cleaned


# ── Vérification ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import pymupdf

    BASE_DIR = Path(__file__).resolve().parent.parent
    PDF_PATH_LOCAL = BASE_DIR / "data" / "raw" / "document_3_catalogue_nature.pdf"

    # Extraire les 23 pages + page 34
    pages_main = extract_selected_pages(PDF_PATH_LOCAL, SELECTED_PAGES)
    pages_p34  = extract_selected_pages(PDF_PATH_LOCAL, [34])
    all_pages  = pages_main + pages_p34

    cleaned_pages = clean_doc3_pages(all_pages)

    # ── Bilan chiffré ─────────────────────────────────────────────────────
    print("=== Bilan du nettoyage ===\n")
    print(f"{'Page':<6} {'Avant':>6} {'Après':>6} {'Diff':>6}")
    print("-" * 30)
    for page in cleaned_pages:
        meta   = page["metadata"]
        before = len(page["raw_content"])
        after  = len(page["content"])
        diff   = after - before
        print(f"  {meta['page']:<4} {before:>6} {after:>6} {diff:>+6}")

    # ── Comparaison avant/après pour pages représentatives ───────────────
    SAMPLE = [18, 20, 28, 34]
    for pnum in SAMPLE:
        page_data = next(
            (p for p in cleaned_pages if p["metadata"]["page"] == pnum), None
        )
        if not page_data:
            continue

        print(f"\n{'=' * 60}")
        print(f"  PAGE {pnum} — AVANT (premiers 400 car.)")
        print(f"{'=' * 60}")
        print(page_data["raw_content"][:400])

        print(f"\n{'=' * 60}")
        print(f"  PAGE {pnum} — APRÈS")
        print(f"{'=' * 60}")
        print(page_data["content"])

    # ── Vérifications des informations importantes ────────────────────────
    print(f"\n{'=' * 60}")
    print("  VÉRIFICATIONS — Informations importantes conservées")
    print(f"{'=' * 60}")

    CHECK_VALUES = [
        (3,  "geai des forêts",          "Espèce animale — page 3"),
        (3,  "musaraigne étrusque",       "Espèce animale — page 3"),
        (8,  "17 parcs",                  "Nombre de parcs nationaux — page 8"),
        (8,  "27 réserves",               "Nombre de réserves — page 8"),
        (8,  "41 zones",                  "Zones humides — page 8"),
        (20, "Ichkeul",                   "Parc Ichkeul — page 20"),
        (20, "Patrimoine mondial",        "UNESCO — page 20"),
        (28, "Bouhedma",                  "Parc Bouhedma — page 28"),
        (28, "addax",                     "Espèce animale — page 28"),
        (32, "fouette-queue",             "Espèce animale — page 32"),
        (32, "250 millions",              "Donnée géologique — page 32"),
        (34, "163 155",                   "Superficie Tunisie — page 34"),
        (34, "1 298",                     "Littoral — page 34"),
        (34, "Dinar Tunisien",            "Monnaie — page 34"),
        (34, "Tunisair",                  "Compagnie aérienne — page 34"),
    ]

    all_ok = True
    for pnum, value, description in CHECK_VALUES:
        page_data = next(
            (p for p in cleaned_pages if p["metadata"]["page"] == pnum), None
        )
        # Normaliser apostrophes et sauts de ligne pour la comparaison
        content_norm = (
            page_data["content"]
            .replace("\n", " ")
            .replace("\u2019", "'")
            .replace("\u2018", "'")
            if page_data else ""
        )
        value_norm = value.replace("\u2019", "'").replace("\u2018", "'")

        if page_data and value_norm.lower() in content_norm.lower():
            print(f"  OK   : {description}")
        else:
            print(f"  MISS : {description} ('{value}')")
            all_ok = False

    # Vérifier que les emails et URLs sont exclus de la page 34
    p34_data = next(
        (p for p in cleaned_pages if p["metadata"]["page"] == 34), None
    )
    if p34_data:
        has_email = re.search(r"\S+@\S+\.\S+", p34_data["content"])
        has_url   = re.search(r"www\.\S+", p34_data["content"])
        if has_email or has_url:
            print("  MISS : Emails ou URLs encore présents dans la page 34")
            all_ok = False
        else:
            print("  OK   : Emails et URLs exclus de la page 34")

    if all_ok:
        print("\n  Toutes les vérifications sont passées.")
    else:
        print("\n  Certaines vérifications ont échoué — revoir le nettoyage.")
