# TuniGuide 🌍

**Assistant documentaire intelligent pour le tourisme en Tunisie**

Projet universitaire — *Conception d'un assistant documentaire intelligent basé sur le RAG pour la découverte touristique et la préparation de séjours personnalisés en Tunisie.*

---

## Présentation

TuniGuide est un assistant conversationnel qui répond aux questions sur le tourisme en Tunisie **exclusivement à partir de documents PDF officiels**. Il cite systématiquement ses sources (nom du document et numéro de page) et refuse d'inventer des informations absentes du corpus.

L'assistant répond en **français ou en anglais** selon la langue de la question.

---

## Architecture technique

```
Question utilisateur
       ↓
Embeddings (Sentence Transformers)
       ↓
Recherche vectorielle (ChromaDB, k=7)
       ↓
Contexte documentaire (chunks + métadonnées)
       ↓
LLM Groq (openai/gpt-oss-120b)
       ↓
Réponse avec citations (document + page)
```

**Stack :**

| Composant | Technologie | Version |
|---|---|---|
| Interface | Streamlit | 1.68.0 |
| Orchestration | LangChain | 1.7.0 |
| Embeddings | paraphrase-multilingual-MiniLM-L12-v2 | — |
| Base vectorielle | ChromaDB (persistant) | 1.5.9 |
| LLM | openai/gpt-oss-120b via Groq | — |
| Extraction PDF | PyMuPDF | 2.2 |
| Python | 3.11.9 | — |

---

## Corpus documentaire

| # | Document | Institution | Langue | Année | Chunks |
|---|---|---|---|---|---|
| 1 | Tunisia 2024 – Guide for Tour Operators, Travel Agents, and Tourists | Carthage Group | Anglais | 2024 | 118 |
| 2 | Le tourisme tunisien en chiffres – Extrait 2023 | ONTT | Français | 2023 | 38 |
| 3 | Catalogue Nature – Discover Tunisia | ONTT | Français | 2016 | 41 |
| 4 | Conseils aux voyageurs – Tunisie | Ministère de l'Europe et des Affaires étrangères (France) | Français | 2026 | 54 |
| | **Total** | | | | **251** |

---

## Installation

### 1. Cloner ou télécharger le projet

```bash
git clone <url-du-repo>
cd TuniGuide
```

### 2. Créer l'environnement virtuel

```powershell
python -m venv .venv
.venv\Scripts\activate
```

### 3. Installer les dépendances

```powershell
pip install -r requirements.txt
```

### 4. Configurer la clé API Groq

Copier `.env.example` en `.env` et renseigner la clé :

```powershell
copy .env.example .env
```

Éditer `.env` :

```
GROQ_API_KEY=votre_cle_api_groq
```

Obtenir une clé gratuite sur [console.groq.com](https://console.groq.com).

---

## Lancement

```powershell
streamlit run app.py
```

L'application s'ouvre automatiquement sur `http://localhost:8501`.

**Premier lancement :** le modèle d'embeddings (~450 Mo) est téléchargé depuis Hugging Face et mis en cache. Les lancements suivants sont instantanés.

---

## Structure du projet

```
TuniGuide/
│
├── app.py                        ← Point d'entrée Streamlit
├── requirements.txt
├── .env                          ← Clé API (ne pas versionner)
├── .env.example                  ← Modèle de configuration
├── .gitignore
│
├── core/
│   ├── rag_service.py            ← Service d'intégration RAG ↔ Streamlit
│   └── test_rag_service.py       ← Tests indépendants du service
│
├── ui/
│   ├── styles.py                 ← Styles CSS (palette Tunisie)
│   ├── components.py             ← Composants réutilisables
│   └── sidebar.py                ← Barre latérale
│
├── src/                          ← Pipeline de traitement documentaire
│   ├── rag_chain.py              ← Chaîne RAG (prompt, retrieval, LLM)
│   ├── vector_store.py           ← Accès ChromaDB
│   ├── embeddings.py             ← Modèle d'embeddings
│   ├── loader.py                 ← Extraction doc 1
│   ├── cleaner.py                ← Nettoyage doc 1
│   ├── chunker.py                ← Chunking doc 1
│   ├── extract_doc2.py           ← Extraction doc 2
│   ├── cleaner_doc2.py           ← Nettoyage doc 2
│   ├── table_formatter.py        ← Conversion tableaux → narratif (doc 2)
│   ├── chunker_doc2.py           ← Chunking doc 2
│   ├── extract_doc3.py           ← Extraction doc 3
│   ├── cleaner_doc3.py           ← Nettoyage doc 3
│   ├── chunker_doc3.py           ← Chunking doc 3
│   ├── extract_doc4.py           ← Extraction doc 4
│   ├── cleaner_doc4.py           ← Nettoyage doc 4
│   ├── chunker_doc4.py           ← Chunking doc 4
│   ├── ingest_doc2.py            ← Ingestion doc 2 dans ChromaDB
│   ├── ingest_doc3.py            ← Ingestion doc 3 dans ChromaDB
│   ├── ingest_doc4.py            ← Ingestion doc 4 dans ChromaDB
│   ├── quality_check_doc2.py     ← Contrôle qualité doc 2
│   ├── quality_check_doc3.py     ← Contrôle qualité doc 3
│   ├── quality_check_doc4.py     ← Contrôle qualité doc 4
│   ├── extract_images.py         ← Extraction images PDF
│   ├── evaluate_rag.py           ← Évaluation RAG (19 questions)
│   └── evaluate_doc4.py          ← Évaluation spécifique doc 4 (17 questions)
│
├── data/
│   ├── raw/                      ← PDF originaux (ne pas modifier)
│   └── processed/
│       ├── chunks/               ← JSON des chunks par document
│       └── images/               ← Images extraites (formulaire PIR doc1)
│
└── vectorstore/                  ← Base ChromaDB persistante (251 chunks)
```

---

## Réingestion des documents

La base vectorielle est déjà prête dans `vectorstore/`. Pour réingérer un document après modification :

```powershell
# Document 2
python src/chunker_doc2.py
python src/ingest_doc2.py

# Document 3
python src/chunker_doc3.py
python src/ingest_doc3.py

# Document 4
python src/chunker_doc4.py
python src/ingest_doc4.py
```

> ⚠️ Ne jamais supprimer le dossier `vectorstore/` manuellement.
> Les scripts `ingest_*.py` suppriment uniquement les anciens chunks du document concerné avant réingestion.

---

## Évaluation

Lancer l'évaluation complète (19 questions, 4 documents) :

```powershell
python src/evaluate_rag.py
```

Lancer l'évaluation spécifique au document 4 (17 questions) :

```powershell
python src/evaluate_doc4.py
```

### Résultats d'évaluation (corpus complet)

| Métrique | Score |
|---|---|
| Retrieval (document correct) | 16/16 — 100% |
| Retrieval (page correcte) | 15/15 — 100% |
| Conformité de langue | 100% |
| Score moyen mots-clés | 85% |
| Refus hors corpus | 1/2* |

*E09 (taux de change) : limite documentée du modèle LLM.

### Résultats évaluation document 4

| Métrique | Score |
|---|---|
| Document 4 récupéré | 14/16 — 88% |
| Valeurs clés présentes | 10/16 — 62% |
| Conformité langue | 16/17 — 94% |
| Refus hors corpus | 1/1 — 100% |

---

## Limites connues

1. **Notation horaire ambiguë (doc1, page 9)** : le document source indique `12:00 a.m.` pour le check-out — notation potentiellement incorrecte dans le document original.
2. **Corpus limité** : 4 documents couvrent la pratique touristique, les statistiques, la nature et la sécurité. Les questions sur les prix, la météo ou les vols sont correctement refusées.
3. **Documents datés** : doc3 date de 2016, doc2 de 2023. Les données peuvent avoir évolué. Le LLM mentionne systématiquement la date des sources.
4. **Règles spécifiques aux Français (doc4)** : certaines formalités (CNI, double nationalité franco-tunisienne) concernent uniquement les ressortissants français — distinction conservée dans les chunks.

---

## Auteur

Projet universitaire — 2026
