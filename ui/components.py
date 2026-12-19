"""
ui/components.py
----------------
Composants réutilisables de l'interface TuniGuide.

Fonctions :
  - render_hero()          : section d'accueil avec logo et titre
  - render_how_it_works()  : cartes explicatives du fonctionnement
  - render_example_questions() : questions d'exemple cliquables
  - render_sources()       : bloc de sources documentaires sous une réponse
  - render_error()         : message d'erreur lisible
  - render_chat_header()   : en-tête de la zone de chat
"""

import streamlit as st


# ── Page d'accueil ────────────────────────────────────────────────────────────

def render_hero():
    """Section héro de la page d'accueil."""
    st.markdown("""
<div class="tg-hero">
    <span class="tg-logo">🌍</span>
    <h1>TuniGuide</h1>
    <p class="subtitle">Explorez la Tunisie avec un assistant documentaire intelligent</p>
</div>
""", unsafe_allow_html=True)


def render_how_it_works():
    """Cartes expliquant le fonctionnement RAG en termes simples."""
    st.markdown("#### Comment ça fonctionne ?")
    c1, c2, c3, c4 = st.columns(4)

    cards = [
        ("💬", "Posez une question",
         "En français ou en anglais sur le tourisme en Tunisie"),
        ("🔍", "Recherche documentaire",
         "Le système recherche dans 3 documents officiels"),
        ("🤖", "Génération de réponse",
         "L'IA formule une réponse fondée sur les documents"),
        ("📄", "Citations",
         "Chaque réponse indique ses sources et numéros de page"),
    ]
    for col, (icon, title, desc) in zip([c1, c2, c3, c4], cards):
        with col:
            st.markdown(f"""
<div class="tg-how-card">
    <span class="icon">{icon}</span>
    <h4>{title}</h4>
    <p>{desc}</p>
</div>
""", unsafe_allow_html=True)


def render_example_questions() -> str | None:
    """
    Affiche des exemples de questions.
    Retourne la question cliquée, ou None si aucune n'est cliquée.
    """
    st.markdown("#### Exemples de questions")

    examples_fr = [
        "Quels sont les parcs nationaux en Tunisie ?",
        "Que faire si mes bagages n'arrivent pas à l'aéroport ?",
        "Quelle est la durée moyenne de séjour à Djerba ?",
        "Quelles espèces animales vivent dans le Sahara tunisien ?",
    ]
    examples_en = [
        "What should I do if I lose my passport in Tunisia?",
        "What are the hotel check-in procedures?",
        "What natural parks are described in the nature catalogue?",
        "What is the total hotel capacity in Tunisia?",
    ]

    col_fr, col_en = st.columns(2)

    clicked = None

    with col_fr:
        st.markdown("**🇫🇷 En français**")
        for q in examples_fr:
            if st.button(q, key=f"ex_fr_{q[:20]}", use_container_width=True):
                clicked = q

    with col_en:
        st.markdown("**🇬🇧 In English**")
        for q in examples_en:
            if st.button(q, key=f"ex_en_{q[:20]}", use_container_width=True):
                clicked = q

    return clicked


# ── Zone de chat ───────────────────────────────────────────────────────────────

def render_chat_header():
    """En-tête de la zone de chat."""
    st.markdown("""
<div class="tg-chat-header">
    <span style="font-size:1.5rem">🤖</span>
    <div>
        <h3 style="margin:0;color:#1A3A5C">TuniGuide — Assistant documentaire</h3>
        <span style="font-size:0.8rem;color:#6B7E8F">
            Basé sur 3 documents officiels · Français & English
        </span>
    </div>
</div>
""", unsafe_allow_html=True)


# ── Sources documentaires ──────────────────────────────────────────────────────

def render_sources(sources: list[dict], is_refusal: bool = False):
    """
    Affiche les sources documentaires sous une réponse.

    Paramètres :
      sources    : liste de dicts issus de rag_service.ask_question()
      is_refusal : si True, n'affiche rien (défense en profondeur)

    N'affiche rien si :
      - is_refusal est True
      - la liste est vide
    """
    if is_refusal or not sources:
        return

    with st.expander(f"📄 Sources documentaires ({len(sources)} référence(s))",
                     expanded=False):
        # Regrouper par document
        docs_seen: dict[str, list] = {}
        for s in sources:
            doc_id = s.get("document_id", s.get("document", ""))
            if doc_id not in docs_seen:
                docs_seen[doc_id] = []
            docs_seen[doc_id].append(s)

        for doc_id, refs in docs_seen.items():
            first = refs[0]
            pages = sorted(set(r["page"] for r in refs
                               if isinstance(r["page"], int)),
                           key=int)
            pages_str = ", ".join(str(p) for p in pages) if pages else "?"

            lang_badge = (
                '<span class="tg-badge">EN</span>'
                if first.get("language", "").lower() == "en"
                else '<span class="tg-badge">FR</span>'
            )

            st.markdown(f"""
<div class="tg-source-item">
    <div class="doc-title">{first.get('document', doc_id)}{lang_badge}</div>
    <div class="doc-meta">
        {first.get('author', '')}
        &nbsp;·&nbsp;
        Année : {first.get('date', '?')}
        &nbsp;·&nbsp;
        Page(s) : {pages_str}
    </div>
</div>
""", unsafe_allow_html=True)


# ── Messages d'erreur ──────────────────────────────────────────────────────────

def render_error(message: str):
    """Affiche un message d'erreur lisible sans détails techniques."""
    st.markdown(f"""
<div class="tg-error">
    ⚠️ {message}
</div>
""", unsafe_allow_html=True)


# ── Message de bienvenue (premier message de TuniGuide) ───────────────────────

WELCOME_MESSAGE = """Bonjour ! Je suis **TuniGuide**, votre assistant documentaire sur le tourisme en Tunisie. 🌍

Je peux répondre à vos questions en **français** ou en **anglais** à partir de trois documents officiels :
- Le guide pratique pour touristes 2024 (Carthage Group)
- Les statistiques du tourisme tunisien 2023 (ONTT)
- Le catalogue nature Discover Tunisia 2016 (ONTT)

Posez votre question ci-dessous !

*Hello! I can also answer your questions in English. Just ask!*"""
