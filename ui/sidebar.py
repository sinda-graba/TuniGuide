"""
ui/sidebar.py
-------------
Barre latérale de l'interface TuniGuide.

Contenu :
  - Identité et présentation
  - Navigation (Accueil / Nouvelle conversation)
  - Catalogue documentaire
  - Informations techniques
"""

import streamlit as st
from core.rag_service import DOCUMENT_CATALOG


def render_sidebar() -> dict:
    """
    Affiche la barre latérale et retourne les actions déclenchées.

    Retourne :
    {
        "go_home":        bool,  # clic sur "Accueil"
        "new_chat":       bool,  # clic sur "Nouvelle conversation"
    }
    """
    actions = {"go_home": False, "new_chat": False}

    with st.sidebar:

        # ── Logo et titre ──────────────────────────────────────────────
        st.markdown("""
<div style="text-align:center;padding:1rem 0 0.5rem">
    <div style="font-size:2.5rem">🌍</div>
    <div style="font-size:1.5rem;font-weight:700;letter-spacing:1px">
        TuniGuide
    </div>
    <div style="font-size:0.8rem;opacity:0.75;margin-top:0.2rem">
        Assistant documentaire touristique
    </div>
</div>
""", unsafe_allow_html=True)

        st.divider()

        # ── Navigation ─────────────────────────────────────────────────
        st.markdown("**🧭 Navigation**")

        if st.button("🏠 Accueil", key="btn_home", use_container_width=True):
            actions["go_home"] = True

        if st.button("✨ Nouvelle conversation",
                     key="btn_new_chat", use_container_width=True):
            actions["new_chat"] = True

        st.divider()

        # ── Corpus documentaire ────────────────────────────────────────
        st.markdown("**📚 Corpus documentaire**")
        st.markdown(
            f"<div style='font-size:0.78rem;opacity:0.7;margin-bottom:0.5rem'>"
            f"{sum(d['chunks'] for d in DOCUMENT_CATALOG.values())} chunks indexés "
            f"· {len(DOCUMENT_CATALOG)} documents</div>",
            unsafe_allow_html=True,
        )

        lang_flags = {"Anglais": "🇬🇧", "Français": "🇫🇷"}

        for doc_id, info in DOCUMENT_CATALOG.items():
            flag = lang_flags.get(info["language"], "📄")
            st.markdown(f"""
<div class="tg-doc-card">
    <div class="doc-name">{flag} {info['short']}</div>
    <div class="doc-info">
        {info['author'].split('(')[0].strip()} · {info['date']} · {info['chunks']} chunks
    </div>
</div>
""", unsafe_allow_html=True)

        st.divider()

        # ── Langues ────────────────────────────────────────────────────
        st.markdown("**🌐 Langues disponibles**")
        st.markdown("""
<div style="font-size:0.85rem;line-height:1.8">
    🇫🇷 Français<br>
    🇬🇧 English
</div>
""", unsafe_allow_html=True)

        st.divider()

        # ── Technologie ────────────────────────────────────────────────
        st.markdown("**⚙️ Technologie**")
        st.markdown("""
<div style="font-size:0.78rem;opacity:0.75;line-height:1.9">
    🔍 RAG (Retrieval-Augmented Generation)<br>
    🧠 LLM : Groq<br>
    📊 Embeddings : Sentence Transformers<br>
    🗄️ Base vectorielle : ChromaDB<br>
    🖥️ Interface : Streamlit
</div>
""", unsafe_allow_html=True)

        st.divider()

        # ── Avertissement sources ──────────────────────────────────────
        st.markdown("""
<div style="font-size:0.72rem;opacity:0.6;line-height:1.6;padding-bottom:1rem">
    ℹ️ Les réponses sont fondées exclusivement sur les documents intégrés.
    Les informations datent de 2016 à 2024 et peuvent ne plus être à jour.
</div>
""", unsafe_allow_html=True)

    return actions
