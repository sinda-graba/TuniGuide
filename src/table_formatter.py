"""
table_formatter.py
------------------
Convertit les tableaux statistiques bruts du document 2
en phrases narratives lisibles par le LLM.

Problème résolu :
  Le texte brut extrait du PDF présente les données sous forme
  de lignes séparées (une valeur par ligne). Le LLM ne peut pas
  associer les chiffres à leurs colonnes ni lire les totaux.

Solution :
  Chaque ligne du tableau est convertie en une phrase narrative
  explicite :
    "DJERBA-ZARZIS : 5* = 3 953 lits, 4* = 25 312 lits, ...,
     Total = 53 114 lits (150 établissements)."

Les 4 pages sont traitées individuellement car leurs structures
de colonnes sont différentes.
"""

import re
from pathlib import Path


# ── Utilitaires ───────────────────────────────────────────────────────────────

def split_lines(text: str) -> list[str]:
    """Découpe le texte en lignes non vides."""
    return [l.strip() for l in text.split("\n") if l.strip()]


def is_number(s: str) -> bool:
    """Retourne True si la chaîne est un nombre (entier, décimal, négatif)."""
    s = s.replace(" ", "").replace("\u202f", "")
    return bool(re.match(r"^-?\d+([.,]\d+)?$", s))


def split_value_cell(s: str) -> list[str]:
    """
    Certaines cellules du PDF contiennent deux valeurs collées
    sur la même ligne (ex. '13 692 10 489' = deux nombres distincts).
    Cette fonction les sépare en valeurs individuelles.

    Stratégie : un nombre avec séparateur de milliers a au plus
    3 chiffres après l'espace. Si on trouve un espace suivi de
    plus de 3 chiffres, c'est le début d'un nouveau nombre.
    """
    s = s.strip()

    # Trouver tous les tokens numériques séparés par des espaces ambigus.
    # Un nombre avec milliers : 1-3 chiffres, espace, exactement 3 chiffres.
    # Deux nombres collés : le deuxième commence après un espace qui suit
    # un groupe de 3 chiffres et est suivi de plus de 3 chiffres.
    tokens = re.findall(r'\d{1,3}(?:\s\d{3})*(?:[.,]\d+)?', s)
    return [t.strip() for t in tokens] if tokens else [s]


def clean_num(s: str) -> str:
    """Nettoie un nombre : conserve les espaces séparateurs de milliers."""
    return s.strip()


# ── Page 5 : Capacité hôtelière par région ────────────────────────────────────
# Colonnes : 5* | 4* | 3* | 2* | 1* | NC | AH | Chambres | Villages |
#            Time share | H.Charme | Gîtes Ruraux | P.F | Motels | Camp | Total
# Suivi de : NB D'ÉTABLISSEMENTS | même 15 valeurs | total établissements

PAGE5_COLS = [
    "5 étoiles", "4 étoiles", "3 étoiles", "2 étoiles", "1 étoile",
    "Non classés", "Appart-hôtels", "Chambres d'hôtes", "Villages de vacances",
    "Time share", "Hôtels de charme", "Gîtes ruraux",
    "Pensions de famille", "Motels", "Campements", "Total"
]

def format_page5(text: str) -> str:
    """Convertit le tableau de capacité hôtelière en phrases narratives."""
    lines = split_lines(text)

    # Supprimer l'en-tête jusqu'à la ligne "Total"
    start = 0
    for i, line in enumerate(lines):
        if line.strip() == "Total":
            start = i + 1
            break

    lines = lines[start:]
    result_parts = []
    i = 0

    while i < len(lines):
        line = lines[i]

        # Détecter une ligne de région (texte non numérique)
        if (not is_number(line) and line != "#"
                and "NB D'ÉTABLISSEMENTS" not in line
                and "NB D" not in line.upper()
                and "TOTAL GENERAL" not in line.upper()):
            region = line

            # Gérer les régions coupées sur deux lignes (ex. "TUNIS-CÔTES DE CART-\nHAGE")
            if region.endswith("-") and i + 1 < len(lines) and not is_number(lines[i+1]):
                i += 1
                region = region[:-1] + lines[i]

            # Collecter les 16 valeurs de lits (elles commencent à i+1)
            vals = []
            j = i + 1
            while j < len(lines) and len(vals) < 16:
                v = lines[j]
                if is_number(v) or v == "#":
                    # Séparer les cellules doubles éventuelles
                    for sub in split_value_cell(v):
                        if len(vals) < 16:
                            vals.append(clean_num(sub))
                    j += 1
                elif "NB D'ÉTABLISSEMENTS" in v:
                    break
                else:
                    break

            # Collecter les valeurs d'établissements
            nb_vals = []
            if j < len(lines) and "NB D'ÉTABLISSEMENTS" in lines[j]:
                j += 1
                while j < len(lines) and len(nb_vals) < 16:
                    v = lines[j]
                    if is_number(v) or v == "#":
                        for sub in split_value_cell(v):
                            if len(nb_vals) < 16:
                                nb_vals.append(clean_num(sub))
                        j += 1
                    else:
                        break

            if len(vals) == 16:
                # Construire la phrase narrative
                details = []
                for col, val in zip(PAGE5_COLS[:-1], vals[:-1]):
                    if val not in ("0", "#"):
                        details.append(f"{col} = {val} lits")

                total = vals[-1]
                nb_total = nb_vals[-1] if len(nb_vals) == 16 else "?"

                phrase = (
                    f"{region} : {', '.join(details) if details else 'aucun hébergement classé'}. "
                    f"Total : {total} lits ({nb_total} établissements)."
                )
                result_parts.append(phrase)
                i = j
            else:
                i += 1
        else:
            i += 1

    # Ajouter le total général.
    # On calcule la somme des totaux régionaux déjà construits (valeur "Total"
    # de chaque phrase narrative) plutôt que de relire les lignes brutes du PDF,
    # dont la dernière ligne contient plusieurs valeurs de colonnes collées
    # (ex. "3 613 34 1 420 230 726") qui produisaient une concaténation erronée.
    total_lits = 0
    total_etab = 0
    parse_ok   = True
    for phrase in result_parts:
        # Chercher "Total : X lits (Y établissements)"
        m_lits = re.search(r"Total\s*:\s*([\d\s]+)\s*lits", phrase)
        m_etab = re.search(r"\(([\d\s]+)\s*établissements\)", phrase)
        if m_lits:
            try:
                total_lits += int(m_lits.group(1).replace(" ", ""))
            except ValueError:
                parse_ok = False
        if m_etab:
            try:
                total_etab += int(m_etab.group(1).replace(" ", ""))
            except ValueError:
                parse_ok = False

    if parse_ok and total_lits > 0:
        result_parts.append(
            f"TOTAL GÉNÉRAL TUNISIE : capacité hôtelière totale = "
            f"{total_lits:,} lits / {total_etab:,} établissements "
            f"(toutes catégories et régions confondues, source O.N.T.T, année 2023)."
            .replace(",", " ")  # formatage espace comme séparateur de milliers
        )

    header = (
        "Tableau : RÉPARTITION DE LA CAPACITÉ HÔTELIÈRE EN LITS "
        "PAR CATÉGORIE ET PAR RÉGION — Source : O.N.T.T — Année : 2023\n\n"
    )
    return header + "\n".join(result_parts)


# ── Page 7 : Arrivées par nationalité ────────────────────────────────────────
# Colonnes : NATIONALITE | 2021 | 2022 | 2023 | ECART EN % 2023/2022

def format_page7(text: str) -> str:
    """Convertit le tableau d'arrivées par nationalité en phrases narratives."""
    lines = split_lines(text)

    # Supprimer l'en-tête
    start = 0
    for i, line in enumerate(lines):
        if line == "ECART EN % 2023/2022":
            start = i + 1
            break

    lines = lines[start:]
    result_parts = []
    i = 0

    while i < len(lines):
        line = lines[i]

        if not is_number(line) and line != "#" and line != "%":
            label = line
            vals  = []
            j = i + 1

            while j < len(lines) and len(vals) < 4:
                v = lines[j]
                if is_number(v) or v == "#":
                    vals.append(clean_num(v))
                    j += 1
                elif v == "%":
                    j += 1  # ignorer les lignes de pourcentage de part
                else:
                    break

            if len(vals) == 4:
                phrase = (
                    f"{label} : 2021 = {vals[0]}, "
                    f"2022 = {vals[1]}, "
                    f"2023 = {vals[2]} arrivées, "
                    f"écart 2023/2022 = {vals[3]}%."
                )
                result_parts.append(phrase)
                i = j
            else:
                i += 1
        else:
            i += 1

    header = (
        "Tableau : ARRIVÉES AUX FRONTIÈRES DES NON-RÉSIDENTS PAR NATIONALITÉ "
        "— Source : O.N.T.T. — Année : 2023\n\n"
    )
    return header + "\n".join(result_parts)


# ── Page 14 : Durée de séjour hôtelier par région ─────────────────────────────
# Colonnes : REGION | 2021 | 2022 | 2023 | ECART EN JOUR 2023/2022

def format_page14(text: str) -> str:
    """Convertit le tableau de durée de séjour en phrases narratives."""
    lines = split_lines(text)

    # Supprimer l'en-tête
    start = 0
    for i, line in enumerate(lines):
        if line == "2023/2022" and i > 0 and "ECART" in lines[i-1]:
            start = i + 1
            break

    lines = lines[start:]
    result_parts = []
    i = 0

    while i < len(lines):
        line = lines[i]

        if not is_number(line) and line != "#":
            region = line
            vals   = []
            j = i + 1

            while j < len(lines) and len(vals) < 4:
                v = lines[j]
                if is_number(v) or v == "#":
                    vals.append(clean_num(v))
                    j += 1
                else:
                    break

            if len(vals) == 4:
                ecart = vals[3]
                ecart_str = (
                    f"stable" if ecart == "#"
                    else f"écart = {ecart} jour"
                )
                phrase = (
                    f"{region} : 2021 = {vals[0]} nuitées, "
                    f"2022 = {vals[1]} nuitées, "
                    f"2023 = {vals[2]} nuitées ({ecart_str})."
                )
                result_parts.append(phrase)
                i = j
            else:
                i += 1
        else:
            i += 1

    header = (
        "Tableau : DURÉE DE SÉJOUR HÔTELIER PAR RÉGION "
        "— Source : O.N.T.T — unité : nuitée — Année : 2023\n\n"
    )
    return header + "\n".join(result_parts)


# ── Page 21 : Entrées aux sites et musées ─────────────────────────────────────
# Colonnes : SITE | 2019 | 2020 | 2021 | 2022 | 2023 | ECART %

def format_page21(text: str) -> str:
    """Convertit le tableau des sites et musées en phrases narratives."""
    lines = split_lines(text)

    # Supprimer l'en-tête
    start = 0
    for i, line in enumerate(lines):
        if "(2023/2022)" in line:
            start = i + 1
            break

    lines = lines[start:]
    result_parts = []
    i = 0

    while i < len(lines):
        line = lines[i]

        # Ignorer "Nombre de", "visiteurs XXXX", "Ecart en %", "(2023/2022)"
        if any(x in line for x in ["Nombre de", "visiteurs", "Ecart", "(2023"]):
            i += 1
            continue

        if not is_number(line) and line != "#" and line != "TOTAL":
            site = line
            vals = []
            j    = i + 1

            while j < len(lines) and len(vals) < 6:
                v = lines[j]
                if is_number(v) or v == "#":
                    vals.append(clean_num(v))
                    j += 1
                elif any(x in v for x in ["Nombre de", "visiteurs", "Ecart"]):
                    j += 1
                else:
                    break

            if len(vals) >= 5:
                # 5 valeurs : 2019, 2020, 2021, 2022, 2023 (+ éventuellement écart)
                v2023 = vals[4]
                ecart = f", écart 2023/2022 = {vals[5]}%" if len(vals) == 6 else ""
                phrase = (
                    f"{site} : "
                    f"2019 = {vals[0]} visiteurs, "
                    f"2020 = {vals[1]} visiteurs, "
                    f"2021 = {vals[2]} visiteurs, "
                    f"2022 = {vals[3]} visiteurs, "
                    f"2023 = {v2023} visiteurs{ecart}."
                )
                result_parts.append(phrase)
                i = j
            elif len(vals) > 0:
                # Site avec données partielles
                phrase = f"{site} : données partielles — {', '.join(vals)} visiteurs."
                result_parts.append(phrase)
                i = j
            else:
                i += 1
        elif line == "TOTAL":
            vals = []
            j    = i + 1
            while j < len(lines) and len(vals) < 6:
                v = lines[j]
                if is_number(v):
                    vals.append(clean_num(v))
                    j += 1
                else:
                    break
            if len(vals) >= 5:
                phrase = (
                    f"TOTAL GÉNÉRAL : "
                    f"2019 = {vals[0]} visiteurs, "
                    f"2020 = {vals[1]} visiteurs, "
                    f"2021 = {vals[2]} visiteurs, "
                    f"2022 = {vals[3]} visiteurs, "
                    f"2023 = {vals[4]} visiteurs"
                    + (f", écart 2023/2022 = {vals[5]}%" if len(vals) == 6 else "") + "."
                )
                result_parts.append(phrase)
            i = j
        else:
            i += 1

    header = (
        "Tableau : ENTRÉES DES VISITEURS AUX SITES ET MUSÉES "
        "— Source : A.M.V.P.P.C — Année : 2023\n\n"
    )
    return header + "\n".join(result_parts)


# ── Dispatcher ────────────────────────────────────────────────────────────────

def format_table(page_number: int, text: str) -> str:
    """
    Applique la bonne fonction de formatage selon le numéro de page.
    Retourne le texte original si la page n'a pas de formateur dédié.
    """
    formatters = {
        5:  format_page5,
        7:  format_page7,
        14: format_page14,
        21: format_page21,
    }
    formatter = formatters.get(page_number)
    if formatter:
        return formatter(text)
    return text


# ── Vérification ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from extract_doc2 import extract_selected_pages, PDF_PATH, SELECTED_PAGES
    from cleaner_doc2 import clean_doc2_pages

    pages   = extract_selected_pages(PDF_PATH, SELECTED_PAGES)
    cleaned = clean_doc2_pages(pages)

    for page in cleaned:
        pnum = page["metadata"]["page"]
        formatted = format_table(pnum, page["content"])

        print(f"{'=' * 60}")
        print(f"  PAGE {pnum} — APRÈS FORMATAGE")
        print(f"{'=' * 60}")
        print(formatted[:1000])
        print()
