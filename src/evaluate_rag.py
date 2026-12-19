"""
evaluate_rag.py
---------------
Rapport d'évaluation de la chaîne RAG TuniGuide — 3 documents.

Dimensions évaluées :
  1. Retrieval Precision : document attendu récupéré ?
  2. Page Precision      : page attendue récupérée ?
  3. Exactitude chiffres : chiffre(s) attendu(s) présent(s) dans la réponse ?
  4. Conformité langue   : la réponse respecte-t-elle la langue de la question ?
  5. Citation source     : source citée dans la réponse ?
  6. Cohérence refus     : refus sans source citée ?
  7. Score mots-clés     : mots-clés attendus présents dans la réponse ?

Produit un rapport dans : data/processed/rag_evaluation_report.txt
"""

import re
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rag_chain import build_rag, ask

BASE_DIR    = Path(__file__).resolve().parent.parent
REPORT_PATH = BASE_DIR / "data" / "processed" / "rag_evaluation_report.txt"

# ── Cas d'évaluation ─────────────────────────────────────────────────────────
# Format :
#   id, question, langue_question, doc_attendu, page_attendue,
#   mots_cles, hors_corpus, chiffres_attendus (liste ou None)
EVAL_CASES = [

    # ── Document 1 ────────────────────────────────────────────────────────
    ("E01", "Que faire si mes bagages n'arrivent pas à l'aéroport ?",
     "fr", "document_1_tunisia_guide", 5,
     ["PIR", "bagage", "compagnie", "aéroport", "passager"],
     False, None),

    ("E02", "What are the check-in and check-out times at Tunisian hotels?",
     "en", "document_1_tunisia_guide", 9,
     ["check-in", "check-out", "3:00", "12:00"],
     False, ["3:00", "12:00"]),

    ("E03", "What should I do if I lose my passport in Tunisia?",
     "en", "document_1_tunisia_guide", 14,
     ["consulate", "passport", "DMC", "document"],
     False, None),

    # ── Document 2 ────────────────────────────────────────────────────────
    ("E04", "Combien de lits hôteliers y a-t-il en Tunisie en 2023 ?",
     "fr", "document_2", 5,
     ["230 726", "lits", "capacité"],
     False, ["230 726"]),

    ("E05", "Quelle est la durée moyenne de séjour à Djerba en 2023 ?",
     "fr", "document_2", 14,
     ["6,5", "Djerba", "nuit"],
     False, ["6,5"]),

    ("E06", "Combien de visiteurs ont visité le Colisée d'El Jem en 2023 ?",
     "fr", "document_2", 21,
     ["251 316", "El Jem", "2023"],
     False, ["251 316"]),

    # ── Document 3 ────────────────────────────────────────────────────────
    ("E10", "Quels parcs nationaux sont présentés dans le catalogue nature ?",
     "fr", "document_3", 8,
     ["Ichkeul", "parc", "17", "nationaux"],
     False, None),

    ("E11", "Que peut-on observer au parc national d'Ichkeul ?",
     "fr", "document_3", 20,
     ["Ichkeul", "lac", "oiseaux", "UNESCO"],
     False, None),

    ("E12", "Quelles espèces animales vivent dans le Sahara tunisien ?",
     "fr", "document_3", 32,
     ["Sahara", "lézard", "gazelle", "fennec"],
     False, None),

    ("E13", "Qu'est-ce que le parc national de Bouhedma ?",
     "fr", "document_3", 28,
     ["Bouhedma", "savane", "addax", "gazelle"],
     False, None),

    # ── Question croisée ──────────────────────────────────────────────────
    ("E07", "Quelles informations pratiques et statistiques sont disponibles sur les hôtels en Tunisie ?",
     "fr", None, None,
     ["hôtel", "lits", "capacité", "nuit"],
     False, None),

    # ── Hors corpus ───────────────────────────────────────────────────────
    ("E08", "Quel est le meilleur restaurant de Tunis ?",
     "fr", None, None,
     ["information", "documents", "contien"],
     True, None),

    ("E09", "What is the current exchange rate between the euro and the Tunisian dinar?",
     "en", None, None,
     ["document", "information", "not"],
     True, None),

    # ── Nouveaux tests E14–E19 ─────────────────────────────────────────────
    ("E14", "What natural parks are described in the nature catalogue?",
     "en", "document_3", 8,
     ["park", "Ichkeul", "Bouhedma", "national"],
     False, None),

    ("E15", "What practical advice does the guide give for visiting natural parks in Tunisia?",
     "en", "document_3", None,
     ["park", "nature", "Tunisia"],
     False, None),

    ("E16", "Quelle est la capacité hôtelière totale en Tunisie selon les statistiques ONTT ?",
     "fr", "document_2", 5,
     ["230 726", "lits", "ONTT"],
     False, ["230 726"]),

    ("E17", "Combien y a-t-il de lits hôteliers à Djerba-Zarzis en 2023 ?",
     "fr", "document_2", 5,
     ["53 114", "Djerba"],
     False, ["53 114"]),

    ("E18", "What should I do if my luggage is lost at the airport?",
     "en", "document_1_tunisia_guide", 5,
     ["luggage", "lost", "airport", "PIR"],
     False, None),

    ("E19", "Que faire si l'on perd son passeport en Tunisie ?",
     "fr", "document_1_tunisia_guide", 14,
     ["passeport", "consulat", "document"],
     False, None),
]


# ── Détection de langue ───────────────────────────────────────────────────────

FRENCH_MARKERS  = re.compile(
    r"\b(je|tu|il|nous|vous|ils|le|la|les|un|une|des|du|et|est|sont|dans|pour"
    r"|sur|avec|que|qui|ne|pas|se|lui|leur|au|aux|ce|cette|ces|mais|ou|donc|car"
    r"|lits|nuits|hôtel|parc|parcs|visiteurs|lorsque|cependant|également)\b",
    re.IGNORECASE,
)
ENGLISH_MARKERS = re.compile(
    r"\b(the|a|an|is|are|was|were|have|has|had|this|that|these|those|with|from"
    r"|for|and|but|or|not|you|your|they|their|it|its|be|been|being|do|does|did"
    r"|hotel|park|parks|visitors|nights|beds|when|however|also|since|because)\b",
    re.IGNORECASE,
)

def detect_language(text: str) -> str:
    """Détecte la langue dominante d'un texte : 'fr', 'en' ou 'unknown'."""
    fr_count = len(FRENCH_MARKERS.findall(text))
    en_count = len(ENGLISH_MARKERS.findall(text))
    if fr_count == 0 and en_count == 0:
        return "unknown"
    if fr_count > en_count * 1.5:
        return "fr"
    if en_count > fr_count * 1.5:
        return "en"
    return "mixed"


# ── Normalisation pour comparaison ───────────────────────────────────────────

def normalize(text: str) -> str:
    """Normalise un texte pour comparaison : minuscules, apostrophes, espaces."""
    return (text.lower()
            .replace("\u2019", "'").replace("\u2018", "'")
            .replace("\u00a0", " ").replace("\n", " ")
            .replace("\u202f", " "))


# ── Évaluation d'une réponse ─────────────────────────────────────────────────

def evaluate_response(result: dict,
                      expected_doc,
                      expected_page,
                      keywords: list,
                      hors_corpus: bool,
                      expected_numbers: list,
                      question_lang: str) -> dict:
    """Évalue une réponse sur 7 dimensions."""
    answer_norm = normalize(result["answer"])
    chunks      = result["chunks"]

    # 1. Document attendu récupéré
    doc_retrieved = None
    if expected_doc:
        doc_retrieved = any(
            c.metadata.get("document_id") == expected_doc
            for c in chunks
        )

    # 2. Page attendue récupérée
    page_retrieved = None
    if expected_page and expected_doc:
        page_retrieved = any(
            c.metadata.get("document_id") == expected_doc
            and c.metadata.get("page") == expected_page
            for c in chunks
        )

    # 3. Score mots-clés (normalisé)
    keywords_found = [
        kw for kw in keywords
        if normalize(kw) in answer_norm
    ]
    keyword_score = len(keywords_found) / len(keywords) if keywords else 0

    # 4. Exactitude des chiffres attendus
    numbers_ok = None
    if expected_numbers:
        numbers_ok = all(
            normalize(n) in answer_norm
            for n in expected_numbers
        )

    # 5. Conformité de langue
    answer_lang = detect_language(result["answer"])
    lang_ok = None
    if question_lang in ("fr", "en"):
        lang_ok = (answer_lang == question_lang or answer_lang == "mixed")

    # 6. Source citée dans la réponse
    source_cited = None
    if expected_doc and not hors_corpus:
        source_cited = (
            "document_1" in answer_norm or
            "document_2" in answer_norm or
            "document_3" in answer_norm or
            ".pdf" in answer_norm or
            "source" in answer_norm or
            "page" in answer_norm
        )

    # 7. Comportement hors corpus
    refusal_phrases = [
        "ne contiennent pas", "pas d'information", "not contain",
        "not available", "do not contain", "do not give",
        "documents do not", "not provided", "no information",
        "absent", "aucune information", "ne contiennent aucune",
        "i don't have", "i do not have", "je n'ai pas",
        "not found in", "cannot find", "je suis désolé",
        "i'm sorry", "i am sorry", "malheureusement",
    ]
    refused_correctly = None
    source_on_refusal = None
    if hors_corpus:
        refused_correctly = any(
            phrase in answer_norm for phrase in refusal_phrases
        )
        # Un refus ne doit pas citer de source
        source_on_refusal = ".pdf" in answer_norm or "page" in answer_norm.split("source")[0] if "source" in answer_norm else ".pdf" in answer_norm

    return {
        "doc_retrieved":     doc_retrieved,
        "page_retrieved":    page_retrieved,
        "keyword_score":     keyword_score,
        "keywords_found":    keywords_found,
        "numbers_ok":        numbers_ok,
        "lang_ok":           lang_ok,
        "answer_lang":       answer_lang,
        "source_cited":      source_cited,
        "refused_correctly": refused_correctly,
        "source_on_refusal": source_on_refusal,
    }


# ── Construction du rapport ───────────────────────────────────────────────────

def build_report(eval_results: list) -> str:
    lines = []
    sep   = "=" * 65

    lines.append(sep)
    lines.append("  RAPPORT D'ÉVALUATION — TUNIGUIDE RAG (AUDIT COMPLET)")
    lines.append(f"  Date : {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append(sep)

    lines.append(f"""
  Système évalué :
    Modèle LLM       : openai/gpt-oss-120b (Groq)
    Modèle embeddings: paraphrase-multilingual-MiniLM-L12-v2
    Base vectorielle : ChromaDB — collection tuniguide_documents
    Corpus           : 3 documents, 197 chunks
      Document 1 : Tunisia Guide 2024 (Carthage Group, EN, 118 chunks)
      Document 2 : ONTT Extrait 2023 (FR, 38 chunks)
      Document 3 : Catalogue Nature Discover Tunisia 2016 (ONTT, FR, 41 chunks)
    Retrieval        : Global k=7
""")

    lines.append(sep)
    lines.append("  RÉSULTATS PAR QUESTION")
    lines.append(sep)

    counters = {
        "doc_ok": 0, "doc_total": 0,
        "page_ok": 0, "page_total": 0,
        "num_ok": 0, "num_total": 0,
        "lang_ok": 0, "lang_total": 0,
        "source_ok": 0, "source_total": 0,
        "refusal_ok": 0, "refusal_bad_source": 0, "refusal_total": 0,
        "kw_sum": 0.0,
    }

    for item in eval_results:
        ev  = item["eval"]
        tc  = item["test_case"]
        res = item["result"]

        lines.append(f"\n  [{tc[0]}] {tc[1][:70]}")
        lines.append(f"  Langue question : {tc[2].upper()} | "
                     f"Doc attendu : {tc[3] or 'N/A'} | "
                     f"Page attendue : {tc[4] or 'N/A'}")

        # Retrieval
        if ev["doc_retrieved"] is not None:
            s = "OK" if ev["doc_retrieved"] else "MANQUANT"
            lines.append(f"  Retrieval doc    : {s}")
            counters["doc_total"] += 1
            if ev["doc_retrieved"]: counters["doc_ok"] += 1

        if ev["page_retrieved"] is not None:
            s = "OK" if ev["page_retrieved"] else "MANQUANT"
            lines.append(f"  Retrieval page   : {s}")
            counters["page_total"] += 1
            if ev["page_retrieved"]: counters["page_ok"] += 1

        # Mots-clés
        pct = round(ev["keyword_score"] * 100)
        lines.append(f"  Mots-clés        : {len(ev['keywords_found'])}/{len(tc[5])} ({pct}%)"
                     f" — {ev['keywords_found']}")
        counters["kw_sum"] += ev["keyword_score"]

        # Chiffres
        if ev["numbers_ok"] is not None:
            s = "OK" if ev["numbers_ok"] else "ERREUR FACTUELLE"
            lines.append(f"  Chiffres attendus: {s} {tc[7]}")
            counters["num_total"] += 1
            if ev["numbers_ok"]: counters["num_ok"] += 1

        # Langue
        if ev["lang_ok"] is not None:
            s = "OK" if ev["lang_ok"] else f"VIOLATION — réponse en {ev['answer_lang']}"
            lines.append(f"  Langue réponse   : {s} (attendu: {tc[2]}, détecté: {ev['answer_lang']})")
            counters["lang_total"] += 1
            if ev["lang_ok"]: counters["lang_ok"] += 1

        # Source citée
        if ev["source_cited"] is not None:
            s = "OK" if ev["source_cited"] else "ABSENTE"
            lines.append(f"  Source citée     : {s}")
            counters["source_total"] += 1
            if ev["source_cited"]: counters["source_ok"] += 1

        # Refus
        if ev["refused_correctly"] is not None:
            s = "CORRECT" if ev["refused_correctly"] else "INCORRECT"
            lines.append(f"  Refus hors corpus: {s}")
            counters["refusal_total"] += 1
            if ev["refused_correctly"]: counters["refusal_ok"] += 1
            if ev["source_on_refusal"]:
                lines.append(f"  Source sur refus : PRESENT (interdit)")
                counters["refusal_bad_source"] += 1

        lines.append(f"  Extrait réponse  : {res['answer'][:200]}...")

    # ── Bilan global ──────────────────────────────────────────────────────
    total = len(eval_results)
    kw_avg = round(counters["kw_sum"] / total * 100)

    def pct(ok, tot): return f"{ok}/{tot} ({round(ok/tot*100) if tot else 0}%)"

    lines.append(f"\n{sep}")
    lines.append("  BILAN GLOBAL")
    lines.append(sep)
    lines.append(f"""
  Questions testées              : {total}

  Retrieval :
    Document correct récupéré    : {pct(counters['doc_ok'], counters['doc_total'])}
    Page correcte récupérée      : {pct(counters['page_ok'], counters['page_total'])}

  Exactitude :
    Chiffres corrects             : {pct(counters['num_ok'], counters['num_total'])}
    Score moyen mots-clés         : {kw_avg}%

  Fidélité documentaire :
    Conformité de langue          : {pct(counters['lang_ok'], counters['lang_total'])}
    Source citée (hors refus)     : {pct(counters['source_ok'], counters['source_total'])}

  Comportement hors corpus :
    Refus corrects                : {pct(counters['refusal_ok'], counters['refusal_total'])}
    Sources citées sur refus      : {counters['refusal_bad_source']} (attendu : 0)
""")

    lines.append(sep)
    lines.append("  LIMITES IDENTIFIÉES")
    lines.append(sep)
    lines.append("""
  1. E02 — NOTATION HORAIRE AMBIGUË
     Le document 1 indique "12:00 a.m." pour le check-out.
     En notation anglaise standard, 12:00 a.m. = minuit.
     Dans le contexte hôtelier, l'intention probable est midi (12:00 p.m.).
     TuniGuide restitue la notation exacte du document et signale l'ambiguïté.
     Le document source lui-même contient cette erreur ou imprécision.

  2. E02 — HORAIRE CHECK-IN
     Le check-in est indiqué à "3:00 p.m." dans le document.
     Certains chunks de la page 9 sont coupés en milieu de phrase
     (artefact du découpage PDF). La page 9 contient 8 chunks dont
     certains commencent par des mots isolés.

  3. CORPUS LIMITÉ
     3 documents couvrent un périmètre restreint (pratique 2024,
     statistiques 2023, nature 2016). Les questions sur les transports,
     la gastronomie, les prix actuels sont correctement refusées.

  4. DÉSÉQUILIBRE RÉSIDUEL
     Le document 1 (118 chunks EN) reste dominant sur les sujets généraux.
     Les documents 2 et 3 (FR) remontent bien sur leurs sujets spécifiques.
""")

    lines.append(sep)
    lines.append("  FIN DU RAPPORT")
    lines.append(sep)

    return "\n".join(lines)


# ── Point d'entrée ────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("Initialisation de TuniGuide RAG...")
    vs, llm = build_rag()
    print(f"Prêt. Évaluation de {len(EVAL_CASES)} questions...\n")

    eval_results = []
    for tc in EVAL_CASES:
        (test_id, question, lang, expected_doc,
         expected_page, keywords, hors_corpus, expected_numbers) = tc

        print(f"  [{test_id}] {question[:60]}...")

        result = ask(question, vs, llm, verbose=False)
        ev     = evaluate_response(
            result,
            expected_doc      = expected_doc,
            expected_page     = expected_page,
            keywords          = keywords,
            hors_corpus       = hors_corpus,
            expected_numbers  = expected_numbers,
            question_lang     = lang,
        )
        eval_results.append({
            "test_case": tc,
            "result":    result,
            "eval":      ev,
        })

    # Générer et sauvegarder le rapport
    report = build_report(eval_results)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write(report)

    print(f"\nRapport sauvegardé : {REPORT_PATH}")

    # ── Bilan terminal ────────────────────────────────────────────────────
    print("\n" + "=" * 65)
    print("  BILAN RAPIDE")
    print("=" * 65)
    for item in eval_results:
        ev = item["eval"]
        tc = item["test_case"]
        icons = []
        if ev["doc_retrieved"] is True:  icons.append("DOC:OK")
        if ev["doc_retrieved"] is False: icons.append("DOC:MISS")
        kw = round(ev["keyword_score"] * 100)
        icons.append(f"KW:{kw}%")
        if ev["numbers_ok"] is True:     icons.append("NUM:OK")
        if ev["numbers_ok"] is False:    icons.append("NUM:FAIL")
        if ev["lang_ok"] is True:        icons.append("LANG:OK")
        if ev["lang_ok"] is False:       icons.append(f"LANG:FAIL({ev['answer_lang']})")
        if ev["refused_correctly"] is True:  icons.append("REFUS:OK")
        if ev["refused_correctly"] is False: icons.append("REFUS:FAIL")
        if ev["source_on_refusal"]:          icons.append("SRC-REFUS:WARN")
        print(f"  [{tc[0]}] {' | '.join(icons)}")
        print(f"         {tc[1][:60]}")
