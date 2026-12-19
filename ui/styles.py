"""
ui/styles.py
------------
Styles CSS pour l'interface TuniGuide.

Palette inspirée de la Tunisie :
  - Bleu profond  : #1A3A5C (mer méditerranéenne)
  - Turquoise     : #0E9AA7 (eaux de Djerba)
  - Blanc         : #FFFFFF
  - Crème clair   : #F8F4EF (sable du désert)
  - Or discret    : #C9A84C (mosaïques)
"""


def get_css() -> str:
    return """
<style>
/* ── Variables globales ─────────────────────────────────────── */
:root {
    --blue-deep:    #1A3A5C;
    --turquoise:    #0E9AA7;
    --turquoise-lt: #E8F7F9;
    --cream:        #F8F4EF;
    --gold:         #C9A84C;
    --text-dark:    #1C2B3A;
    --text-muted:   #6B7E8F;
    --white:        #FFFFFF;
    --shadow:       0 2px 12px rgba(26,58,92,0.10);
    --radius:       12px;
}

/* ── Corps général ──────────────────────────────────────────── */
.stApp {
    background-color: var(--cream);
    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
}

/* ── Sidebar ────────────────────────────────────────────────── */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, var(--blue-deep) 0%, #0F2540 100%);
    color: var(--white);
}
[data-testid="stSidebar"] * {
    color: var(--white) !important;
}
[data-testid="stSidebar"] .stMarkdown h1,
[data-testid="stSidebar"] .stMarkdown h2,
[data-testid="stSidebar"] .stMarkdown h3 {
    color: var(--turquoise) !important;
}
[data-testid="stSidebar"] hr {
    border-color: rgba(255,255,255,0.15) !important;
}

/* ── En-tête de la page d'accueil ───────────────────────────── */
.tg-hero {
    background: linear-gradient(135deg, var(--blue-deep) 0%, #0E6B7A 100%);
    border-radius: var(--radius);
    padding: 2.5rem 2rem;
    text-align: center;
    color: var(--white);
    margin-bottom: 1.5rem;
    box-shadow: var(--shadow);
}
.tg-hero h1 {
    font-size: 2.4rem;
    font-weight: 700;
    margin: 0 0 0.4rem;
    letter-spacing: -0.5px;
}
.tg-hero .subtitle {
    font-size: 1.15rem;
    opacity: 0.88;
    margin: 0;
}
.tg-logo {
    font-size: 3rem;
    margin-bottom: 0.5rem;
    display: block;
}

/* ── Cartes de fonctionnement ────────────────────────────────── */
.tg-how-card {
    background: var(--white);
    border-radius: var(--radius);
    padding: 1rem 1.2rem;
    text-align: center;
    box-shadow: var(--shadow);
    border-top: 3px solid var(--turquoise);
}
.tg-how-card .icon { font-size: 1.8rem; }
.tg-how-card h4 {
    color: var(--blue-deep);
    margin: 0.4rem 0 0.2rem;
    font-size: 0.95rem;
    font-weight: 600;
}
.tg-how-card p {
    color: var(--text-muted);
    font-size: 0.82rem;
    margin: 0;
}

/* ── Exemples de questions ───────────────────────────────────── */
.tg-example {
    background: var(--turquoise-lt);
    border-left: 3px solid var(--turquoise);
    border-radius: 0 var(--radius) var(--radius) 0;
    padding: 0.6rem 1rem;
    margin: 0.35rem 0;
    color: var(--text-dark);
    font-size: 0.9rem;
    cursor: default;
}

/* ── Zone de chat ────────────────────────────────────────────── */
.tg-chat-header {
    background: var(--white);
    border-radius: var(--radius) var(--radius) 0 0;
    padding: 1rem 1.5rem;
    border-bottom: 2px solid var(--turquoise-lt);
    display: flex;
    align-items: center;
    gap: 0.75rem;
    box-shadow: var(--shadow);
    margin-bottom: 0;
}
.tg-chat-header h3 {
    color: var(--blue-deep);
    margin: 0;
    font-size: 1.1rem;
}

/* ── Bulles de messages ──────────────────────────────────────── */
[data-testid="stChatMessage"] {
    border-radius: var(--radius) !important;
    margin-bottom: 0.6rem !important;
}

/* Bulle assistant : fond blanc, texte foncé */
[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-assistant"]),
[data-testid="stChatMessage"][data-role="assistant"] {
    background-color: var(--white) !important;
    border: 1px solid rgba(14,154,167,0.2) !important;
    box-shadow: var(--shadow) !important;
}

/* Bulle utilisateur : fond turquoise très clair */
[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]),
[data-testid="stChatMessage"][data-role="user"] {
    background-color: var(--turquoise-lt) !important;
    border: 1px solid rgba(14,154,167,0.3) !important;
}

/* Texte dans les bulles : toujours foncé et lisible */
[data-testid="stChatMessage"] p,
[data-testid="stChatMessage"] li,
[data-testid="stChatMessage"] span,
[data-testid="stChatMessage"] div {
    color: var(--text-dark) !important;
}

/* Code inline dans les réponses du LLM :
   neutralise le fond sombre des citations 【...】 */
[data-testid="stChatMessage"] code,
[data-testid="stChatMessage"] .stCode,
[data-testid="stChatMessage"] pre {
    background-color: rgba(14,154,167,0.08) !important;
    color: var(--blue-deep) !important;
    border: 1px solid rgba(14,154,167,0.2) !important;
    border-radius: 4px !important;
    padding: 0.1em 0.4em !important;
    font-size: 0.88em !important;
}

/* Liens dans les bulles */
[data-testid="stChatMessage"] a {
    color: var(--turquoise) !important;
}

/* ── Bloc source ─────────────────────────────────────────────── */
.tg-source-item {
    background: var(--turquoise-lt);
    border: 1px solid rgba(14,154,167,0.25);
    border-radius: 8px;
    padding: 0.6rem 0.9rem;
    margin: 0.3rem 0;
    font-size: 0.85rem;
}
.tg-source-item .doc-title {
    color: var(--blue-deep);
    font-weight: 600;
}
.tg-source-item .doc-meta {
    color: var(--text-muted);
    font-size: 0.78rem;
}

/* ── Badge de langue ─────────────────────────────────────────── */
.tg-badge {
    display: inline-block;
    background: var(--turquoise);
    color: var(--white) !important;
    border-radius: 20px;
    padding: 0.1rem 0.6rem;
    font-size: 0.72rem;
    font-weight: 600;
    margin-left: 0.4rem;
    vertical-align: middle;
}

/* ── Message d'erreur ────────────────────────────────────────── */
.tg-error {
    background: #FFF3F3;
    border-left: 3px solid #E53935;
    border-radius: 0 8px 8px 0;
    padding: 0.75rem 1rem;
    color: #B71C1C;
    font-size: 0.9rem;
}

/* ── Bouton primaire ─────────────────────────────────────────── */
.stButton > button[kind="primary"],
.stButton > button {
    background-color: var(--turquoise) !important;
    color: var(--white) !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    padding: 0.5rem 1.5rem !important;
    transition: background 0.2s;
}
.stButton > button:hover {
    background-color: var(--blue-deep) !important;
}

/* ── Input de chat ────────────────────────────────────────────── */
[data-testid="stChatInputTextArea"] {
    border-radius: 8px !important;
}

/* ── Expander sources ────────────────────────────────────────── */
[data-testid="stExpander"] {
    background: var(--white) !important;
    border: 1px solid rgba(14,154,167,0.3) !important;
    border-radius: 8px !important;
}
[data-testid="stExpander"] summary,
[data-testid="stExpander"] summary p,
[data-testid="stExpander"] summary span {
    color: var(--blue-deep) !important;
    font-weight: 600 !important;
}
[data-testid="stExpander"] > div {
    background: var(--white) !important;
}

/* ── Document card sidebar ───────────────────────────────────── */
.tg-doc-card {
    background: rgba(255,255,255,0.08);
    border-left: 3px solid var(--turquoise);
    border-radius: 0 8px 8px 0;
    padding: 0.6rem 0.8rem;
    margin: 0.4rem 0;
}
.tg-doc-card .doc-name {
    font-size: 0.85rem;
    font-weight: 600;
    color: var(--white);
}
.tg-doc-card .doc-info {
    font-size: 0.75rem;
    opacity: 0.75;
}
</style>
"""
