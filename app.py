"""
app.py
------
Point d'entrée de l'application TuniGuide.

Lancement :
    streamlit run app.py

Architecture :
    app.py → core/rag_service.py → src/rag_chain.py → ChromaDB + Groq

L'interface gère deux vues :
    - "home"  : page d'accueil avec présentation et exemples
    - "chat"  : interface conversationnelle

Navigation stockée dans st.session_state["view"].
"""

import sys
from pathlib import Path

import streamlit as st

# ── Résolution des chemins ────────────────────────────────────────────────────
# Garantit que core/ et src/ sont accessibles quel que soit le répertoire
# depuis lequel streamlit est lancé.
_ROOT = Path(__file__).resolve().parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

# ── Imports de l'application ──────────────────────────────────────────────────
from core.rag_service import initialize_rag, ask_question
from ui.styles import get_css
from ui.sidebar import render_sidebar
from ui.components import (
    render_hero,
    render_how_it_works,
    render_example_questions,
    render_chat_header,
    render_sources,
    render_error,
    WELCOME_MESSAGE,
)

# ── Configuration de la page Streamlit ───────────────────────────────────────
st.set_page_config(
    page_title="TuniGuide — Assistant touristique",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        "About": "TuniGuide — Assistant documentaire RAG sur le tourisme en Tunisie.",
    },
)

# ── Injection des styles CSS ──────────────────────────────────────────────────
st.markdown(get_css(), unsafe_allow_html=True)


# ── Initialisation du RAG (une seule fois par session) ───────────────────────
@st.cache_resource(show_spinner=False)
def get_rag_components():
    """
    Charge le modèle d'embeddings, ChromaDB et le LLM.
    Mis en cache : ne s'exécute qu'une seule fois par démarrage du serveur.
    """
    return initialize_rag()


# ── Initialisation de la session ─────────────────────────────────────────────
def init_session():
    """Initialise les variables de session si elles n'existent pas."""
    defaults = {
        "view":     "home",   # "home" | "chat"
        "messages": [],       # [{"role": "user"|"assistant", "content": str,
                              #   "sources": list, "is_refusal": bool}]
        "rag_ready": False,
        "rag_error": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def reset_conversation():
    """Réinitialise uniquement l'historique de conversation."""
    st.session_state["messages"] = []


# ── Chargement des composants RAG ─────────────────────────────────────────────
def load_rag():
    """
    Tente de charger les composants RAG.
    Met à jour rag_ready et rag_error dans session_state.
    """
    if st.session_state.get("rag_ready"):
        return True

    try:
        with st.spinner("Initialisation de TuniGuide…"):
            vs, llm = get_rag_components()
        st.session_state["rag_ready"] = True
        st.session_state["rag_error"] = None
        st.session_state["_vs"]  = vs
        st.session_state["_llm"] = llm
        return True
    except Exception as e:
        msg = str(e)
        if "GROQ_API_KEY" in msg or "api_key" in msg.lower():
            user_msg = "Clé API Groq manquante ou invalide. Vérifiez votre fichier .env."
        elif "chroma" in msg.lower() or "vectorstore" in msg.lower():
            user_msg = "Base documentaire introuvable. Vérifiez le dossier vectorstore/."
        else:
            user_msg = "Impossible d'initialiser TuniGuide. Vérifiez la configuration."
        st.session_state["rag_error"] = user_msg
        st.session_state["rag_ready"] = False
        return False


# ── Vue : Page d'accueil ──────────────────────────────────────────────────────
def render_home():
    """Affiche la page d'accueil."""

    render_hero()

    # Bouton principal
    col_btn = st.columns([2, 1, 2])[1]
    with col_btn:
        if st.button("💬 Commencer une conversation",
                     use_container_width=True, type="primary"):
            st.session_state["view"] = "chat"
            st.rerun()

    st.markdown("<br>", unsafe_allow_html=True)
    render_how_it_works()

    st.markdown("<br>", unsafe_allow_html=True)

    # Exemples de questions
    clicked = render_example_questions()
    if clicked:
        # L'utilisateur a cliqué sur un exemple → aller directement au chat
        st.session_state["view"] = "chat"
        st.session_state["_pending_question"] = clicked
        st.rerun()

    # Affichage de l'erreur RAG si présente
    if st.session_state.get("rag_error"):
        st.markdown("<br>", unsafe_allow_html=True)
        render_error(st.session_state["rag_error"])


# ── Vue : Interface de chat ───────────────────────────────────────────────────
def render_chat():
    """Affiche l'interface conversationnelle."""

    render_chat_header()

    # Si RAG non disponible, afficher l'erreur
    if not st.session_state.get("rag_ready"):
        render_error(
            st.session_state.get("rag_error",
                "Le service RAG n'est pas disponible. Veuillez relancer l'application.")
        )
        return

    vs  = st.session_state.get("_vs")
    llm = st.session_state.get("_llm")

    # Afficher le message de bienvenue si la conversation est vide
    if not st.session_state["messages"]:
        with st.chat_message("assistant", avatar="🌍"):
            st.markdown(WELCOME_MESSAGE)

    # Afficher l'historique de la conversation
    for msg in st.session_state["messages"]:
        avatar = "👤" if msg["role"] == "user" else "🌍"
        with st.chat_message(msg["role"], avatar=avatar):
            st.markdown(msg["content"])
            # Afficher les sources uniquement si :
            # - c'est une réponse de l'assistant
            # - ce n'est pas un refus
            # - des sources sont disponibles
            if (msg["role"] == "assistant"
                    and not msg.get("is_refusal", False)
                    and msg.get("sources")):
                render_sources(msg["sources"])

    # Traiter une question en attente (depuis la page d'accueil)
    pending = st.session_state.pop("_pending_question", None)

    # Input de l'utilisateur
    user_input = st.chat_input(
        "Posez votre question sur le tourisme en Tunisie… / Ask your question…"
    )

    # Utiliser la question en attente ou l'input direct
    question = pending or user_input

    if question:
        question = question.strip()
        if not question:
            return

        # Afficher le message de l'utilisateur
        with st.chat_message("user", avatar="👤"):
            st.markdown(question)

        st.session_state["messages"].append({
            "role":      "user",
            "content":   question,
            "sources":   [],
            "is_refusal": False,
        })

        # Générer la réponse
        with st.chat_message("assistant", avatar="🌍"):
            with st.spinner("TuniGuide recherche dans les documents…"):
                result = ask_question(question, vs, llm)

            if not result["success"]:
                render_error(result["error"])
                st.session_state["messages"].append({
                    "role":       "assistant",
                    "content":    f"⚠️ {result['error']}",
                    "sources":    [],
                    "is_refusal": False,
                })
            else:
                st.markdown(result["answer"])
                # Afficher les sources uniquement si ce n'est pas un refus
                if not result["is_refusal"] and result["sources"]:
                    render_sources(result["sources"])

                st.session_state["messages"].append({
                    "role":       "assistant",
                    "content":    result["answer"],
                    "sources":    result["sources"],
                    "is_refusal": result["is_refusal"],
                })


# ── Boucle principale ─────────────────────────────────────────────────────────
def main():
    init_session()

    # Chargement du RAG (silencieux si déjà chargé)
    load_rag()

    # Sidebar — récupère les actions de navigation
    actions = render_sidebar()

    # Traitement des actions de navigation
    if actions["go_home"]:
        st.session_state["view"] = "home"
        st.rerun()

    if actions["new_chat"]:
        reset_conversation()
        st.session_state["view"] = "chat"
        st.rerun()

    # Rendu de la vue courante
    if st.session_state["view"] == "home":
        render_home()
    else:
        render_chat()


if __name__ == "__main__":
    main()
