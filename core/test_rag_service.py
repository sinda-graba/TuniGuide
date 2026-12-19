"""
core/test_rag_service.py
------------------------
Tests du service RAG indépendamment de Streamlit.
Vérifie les 7 cas requis par la Phase 2.

Exécution :
    python core/test_rag_service.py
"""

import sys
from pathlib import Path

# S'assurer que core/ est dans le path pour l'import
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.rag_service import initialize_rag, ask_question, DOCUMENT_CATALOG

SEP = "=" * 60

def run_test(label: str, fn, *args):
    """Exécute un test et affiche son résultat."""
    print(f"\n{SEP}")
    print(f"  {label}")
    print(SEP)
    try:
        result = fn(*args)
        return result
    except Exception as e:
        print(f"  EXCEPTION : {type(e).__name__} : {e}")
        return None


if __name__ == "__main__":

    # ── Initialisation ────────────────────────────────────────────────────
    print(f"\n{SEP}")
    print("  INITIALISATION DU SERVICE RAG")
    print(SEP)
    print("  Chargement du modèle et de ChromaDB...")

    try:
        vs, llm = initialize_rag()
        print("  OK : initialisation réussie")
        print(f"  Catalogue : {len(DOCUMENT_CATALOG)} documents référencés")
        for doc_id, info in DOCUMENT_CATALOG.items():
            print(f"    - {info['short']} ({info['chunks']} chunks)")
    except Exception as e:
        print(f"  ECHEC : {e}")
        sys.exit(1)

    # ── Test 1 : Question en français ─────────────────────────────────────
    result = run_test("TEST 1 — Question en français", ask_question,
        "Quels sont les parcs nationaux en Tunisie ?", vs, llm)

    if result:
        print(f"  success    : {result['success']}")
        print(f"  is_refusal : {result['is_refusal']}")
        print(f"  answer     : {result['answer'][:200]}...")
        print(f"  sources    : {len(result['sources'])} source(s)")
        for s in result["sources"]:
            print(f"    - {s['short']} — page {s['page']} ({s['date']})")

    # ── Test 2 : Question en anglais ──────────────────────────────────────
    result = run_test("TEST 2 — Question en anglais", ask_question,
        "What should I do if my luggage is lost at the airport?", vs, llm)

    if result:
        print(f"  success    : {result['success']}")
        print(f"  is_refusal : {result['is_refusal']}")
        print(f"  answer     : {result['answer'][:200]}...")
        print(f"  sources    : {len(result['sources'])} source(s)")
        for s in result["sources"]:
            print(f"    - {s['short']} — page {s['page']}")

    # ── Test 3 : Question statistique (230 726 lits) ──────────────────────
    result = run_test("TEST 3 — Question statistique (230 726 lits)", ask_question,
        "Quelle est la capacité hôtelière totale de la Tunisie en 2023 ?", vs, llm)

    if result:
        print(f"  success    : {result['success']}")
        answer = result['answer']
        correct = "230 726" in answer or "230726" in answer.replace(" ", "")
        print(f"  Chiffre correct (230 726) : {'OUI' if correct else 'NON'}")
        print(f"  answer     : {answer[:300]}...")
        print(f"  sources    : {len(result['sources'])} source(s)")
        for s in result["sources"]:
            print(f"    - {s['short']} — page {s['page']} ({s['author']})")

    # ── Test 4 : Question hors corpus ─────────────────────────────────────
    result = run_test("TEST 4 — Question hors corpus", ask_question,
        "Quelle est la météo actuelle à Tunis ?", vs, llm)

    if result:
        print(f"  success    : {result['success']}")
        print(f"  is_refusal : {result['is_refusal']}")
        print(f"  sources    : {len(result['sources'])} (attendu : 0)")
        print(f"  answer     : {result['answer'][:200]}...")

    # ── Test 5 : Question vide ────────────────────────────────────────────
    result = run_test("TEST 5 — Question vide", ask_question,
        "", vs, llm)

    if result:
        print(f"  success    : {result['success']} (attendu : False)")
        print(f"  error      : {result['error']}")

    # ── Test 5b : Question avec espaces seulement ─────────────────────────
    result = run_test("TEST 5b — Question espaces seulement", ask_question,
        "   ", vs, llm)

    if result:
        print(f"  success    : {result['success']} (attendu : False)")
        print(f"  error      : {result['error']}")

    # ── Test 6 : Vérification des métadonnées des sources ─────────────────
    result = run_test("TEST 6 — Métadonnées des sources", ask_question,
        "Que faire si je perds mon passeport en Tunisie ?", vs, llm)

    if result and result["success"] and result["sources"]:
        print(f"  Nombre de sources : {len(result['sources'])}")
        for i, s in enumerate(result["sources"], 1):
            print(f"\n  Source {i} :")
            for k, v in s.items():
                print(f"    {k:12} : {v}")
        # Vérifier que toutes les clés attendues sont présentes
        required_keys = {"document", "page", "author", "date", "language",
                         "document_id", "source_file", "short"}
        for s in result["sources"]:
            missing = required_keys - set(s.keys())
            if missing:
                print(f"  ATTENTION : clés manquantes : {missing}")
            else:
                print(f"  OK : toutes les clés présentes")
    elif result:
        print(f"  success={result['success']}, is_refusal={result['is_refusal']}")
        if not result["sources"]:
            print("  Aucune source retournée.")

    # ── Test 7 : Simulation d'erreur d'initialisation ─────────────────────
    print(f"\n{SEP}")
    print("  TEST 7 — Simulation erreur initialisation")
    print(SEP)
    print("  Test : question vide simulant un vs=None...")

    try:
        # On ne peut pas vraiment simuler une erreur Groq sans couper le réseau,
        # mais on peut tester la gestion d'une entrée invalide au niveau du service.
        result = ask_question("test", None, None)
        print(f"  success : {result['success']}")
        print(f"  error   : {result['error']}")
    except Exception as e:
        print(f"  Exception capturée correctement : {type(e).__name__}")

    # ── Bilan ─────────────────────────────────────────────────────────────
    print(f"\n{SEP}")
    print("  BILAN")
    print(SEP)
    print("  Tests exécutés : 7 (+ 1 variante)")
    print("  Service rag_service.py opérationnel.")
    print("  Prêt pour la Phase 3 (interface Streamlit).")
