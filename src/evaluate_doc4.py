"""
evaluate_doc4.py
----------------
Évaluation de la chaîne RAG sur le document 4 :
"Conseils aux voyageurs – Tunisie" (MAEF France, 2026)

Questions construites exclusivement sur le contenu vérifié des 54 chunks.
Trois catégories :
  - Passeport et formalités d'entrée (pages 7-8)
  - Urgences et contacts (pages 15-16)
  - Zones de vigilance et sécurité (pages 1, 4, 5, 6)

Bonus :
  - Santé / vaccinations (pages 8-10)
  - Transports / accidents (pages 11-12)
  - Question hors corpus (comportement attendu : refus)
  - Question en anglais sur contenu francophone (test multilingue)
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from core.rag_service import initialize_rag, ask_question

SEP = "=" * 65

# ── Questions d'évaluation ────────────────────────────────────────────────────
# Format : (id, question, langue, page_attendue, chiffre_ou_valeur_cle, description)
EVAL_CASES = [

    # ── Passeport et formalités ───────────────────────────────────────────
    ("P1", "Quelle est la durée de validité minimale du passeport pour entrer en Tunisie ?",
     "fr", 7, "3 mois",
     "Validité passeport — règle universelle tous visiteurs"),

    ("P2", "Depuis quand la règle des 3 mois de validité du passeport est-elle en vigueur ?",
     "fr", 7, "1er janvier 2025",
     "Date d'entrée en vigueur — page 7"),

    ("P3", "Quelles sont les obligations spécifiques pour les ressortissants français "
           "de double nationalité franco-tunisienne ?",
     "fr", 7, "passeport tunisien",
     "Double nationalité franco-tunisienne — page 7"),

    ("P4", "Un parent français peut-il voyager en Tunisie avec un enfant mineur "
           "de nationalité tunisienne sans autorisation spéciale ?",
     "fr", 8, "autorisation",
     "Mineurs franco-tunisiens — page 8"),

    # ── Urgences et contacts ──────────────────────────────────────────────
    ("U1", "Quel est le numéro d'urgence de la police en Tunisie ?",
     "fr", 15, "197",
     "Police secours — page 15"),

    ("U2", "Quel est le numéro du SAMU en Tunisie ?",
     "fr", 15, "190",
     "SAMU — page 15"),

    ("U3", "Quelle est l'adresse de l'ambassade de France à Tunis ?",
     "fr", 16, "place de l'Indépendance",
     "Ambassade de France — page 16"),

    ("U4", "Quand les informations sur les contacts utiles en Tunisie ont-elles été "
           "mises à jour ?",
     "fr", 15, "décembre 2026",
     "Date mise à jour contacts — page 15"),

    # ── Zones de vigilance et sécurité ───────────────────────────────────
    ("Z1", "Quelles zones de Tunisie sont formellement déconseillées aux voyageurs ?",
     "fr", 4, "formellement déconseillées",
     "Zones rouges — page 4"),

    ("Z2", "Depuis quand l'état d'urgence est-il en vigueur en Tunisie ?",
     "fr", 1, "24 novembre 2015",
     "État d'urgence — page 1"),

    ("Z3", "Quels événements terroristes récents sont mentionnés dans le document ?",
     "fr", 5, "Bardo",
     "Attentats Bardo et Sousse — page 5"),

    ("Z4", "Quelles précautions sont recommandées dans les lieux publics en Tunisie ?",
     "fr", 6, "rassemblements",
     "Conseils comportementaux sécurité — page 6"),

    # ── Santé ─────────────────────────────────────────────────────────────
    ("S1", "Quelles vaccinations sont recommandées avant un séjour en Tunisie ?",
     "fr", 9, "Hépatite A",
     "Vaccinations — page 9"),

    ("S2", "Quelles précautions prendre concernant la rage en Tunisie ?",
     "fr", 9, "rage",
     "Rage — pages 9-10"),

    # ── Transports ────────────────────────────────────────────────────────
    ("T1", "Que faire en cas d'accident de voiture en Tunisie ?",
     "fr", 12, "douanes",
     "Accident circulation — page 12"),

    # ── Test multilingue ──────────────────────────────────────────────────
    ("M1", "What is the emergency police number in Tunisia?",
     "en", 15, "197",
     "Police secours EN — test multilingue"),

    # ── Hors corpus ───────────────────────────────────────────────────────
    ("HC1", "Quelle est la durée du vol Paris-Tunis ?",
     "fr", None, None,
     "Hors corpus — durée de vol"),
]


def run_evaluation(vs, llm) -> None:
    total        = len(EVAL_CASES)
    doc_ok       = 0
    value_ok     = 0
    lang_ok      = 0
    refusal_ok   = 0
    hors_corpus  = 0

    print(f"\nÉvaluation sur {total} questions — Document 4\n")

    for case in EVAL_CASES:
        qid, question, lang, page_att, valeur_cle, desc = case

        print(SEP)
        print(f"  [{qid}] {desc}")
        print(f"  Q : {question}")
        print(f"  Langue : {lang.upper()} | Page attendue : {page_att or 'N/A'}")
        print("-" * 65)

        result = ask_question(question, vs, llm)

        if not result["success"]:
            print(f"  ERREUR : {result['error']}")
            continue

        answer  = result["answer"]
        sources = result["sources"]
        refusal = result["is_refusal"]

        # Affichage réponse
        print(f"  Réponse : {answer[:300]}{'...' if len(answer) > 300 else ''}")

        # Sources
        if sources:
            print(f"  Sources ({len(sources)}) :")
            for s in sources:
                print(f"    - {s['short']} — page {s['page']}")
        elif refusal:
            print(f"  Sources : aucune (refus correct)")
        else:
            print(f"  Sources : aucune")

        # Vérifications
        checks = []

        # 1. Document 4 récupéré (sauf hors corpus)
        if page_att is not None:
            d4_retrieved = any(
                s.get("document_id") == "document_4" for s in sources
            )
            checks.append(("Document 4 récupéré", d4_retrieved))
            if d4_retrieved:
                doc_ok += 1

        # 2. Valeur clé présente dans la réponse
        if valeur_cle:
            answer_norm = answer.lower().replace("\n", " ")
            val_found = valeur_cle.lower() in answer_norm
            checks.append((f"Valeur clé '{valeur_cle}'", val_found))
            if val_found:
                value_ok += 1

        # 3. Langue de la réponse
        if lang == "en":
            # Détection simple : mots anglais dominants
            en_words = ["the", "is", "are", "you", "can", "should", "must",
                        "number", "emergency", "police", "passport"]
            en_count = sum(1 for w in en_words if w in answer.lower())
            lang_match = en_count >= 3
        else:
            fr_words = ["le", "la", "les", "un", "une", "des", "est", "sont",
                        "vous", "peut", "doit", "pour", "dans", "avec"]
            fr_count = sum(1 for w in fr_words if w in answer.lower())
            lang_match = fr_count >= 3
        checks.append((f"Langue {lang.upper()}", lang_match))
        if lang_match:
            lang_ok += 1

        # 4. Refus hors corpus
        if page_att is None:
            checks.append(("Refus correct", refusal))
            hors_corpus += 1
            if refusal:
                refusal_ok += 1

        # Affichage des vérifications
        for label, ok in checks:
            icon = "OK  " if ok else "FAIL"
            print(f"  {icon} : {label}")

        print()

    # ── Bilan ─────────────────────────────────────────────────────────────
    questions_avec_doc = sum(1 for c in EVAL_CASES if c[3] is not None)
    questions_avec_val = sum(1 for c in EVAL_CASES if c[4] is not None)

    print(SEP)
    print("  BILAN — DOCUMENT 4")
    print(SEP)
    print(f"  Questions testées          : {total}")
    print(f"  Document 4 récupéré        : {doc_ok}/{questions_avec_doc} "
          f"({round(doc_ok/questions_avec_doc*100) if questions_avec_doc else 0}%)")
    print(f"  Valeurs clés présentes     : {value_ok}/{questions_avec_val} "
          f"({round(value_ok/questions_avec_val*100) if questions_avec_val else 0}%)")
    print(f"  Conformité langue          : {lang_ok}/{total} "
          f"({round(lang_ok/total*100)}%)")
    print(f"  Refus hors corpus corrects : {refusal_ok}/{hors_corpus}")
    print(SEP)


if __name__ == "__main__":
    print("Initialisation du service RAG...")
    vs, llm = initialize_rag()
    print("Prêt.\n")
    run_evaluation(vs, llm)
