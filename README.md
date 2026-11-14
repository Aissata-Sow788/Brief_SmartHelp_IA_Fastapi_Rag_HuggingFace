# SmartHelp IA — API de triage automatique des réclamations e-commerce

> Documentation complète du projet — pensée pour que n'importe qui (même sans avoir suivi son développement) puisse comprendre, installer et faire fonctionner l'application de A à Z.

---

## Table des matières

1. [Le problème que ce projet résout](#1-le-problème-que-ce-projet-résout)
2. [Vue d'ensemble de l'architecture](#2-vue-densemble-de-larchitecture)
3. [Arborescence du projet](#3-arborescence-du-projet)
4. [Installation et démarrage](#4-installation-et-démarrage)
5. [L'endpoint API : POST /support-ticket](#5-lendpoint-api--post-support-ticket)
6. [Explication détaillée de chaque module](#6-explication-détaillée-de-chaque-module)
7. [Variables d'environnement (.env)](#7-variables-denvironnement-env)
8. [Comment tester le projet](#8-comment-tester-le-projet)
9. [Limites connues et pistes d'amélioration](#9-limites-connues-et-pistes-damélioration)
10. [Workflow Git utilisé](#10-workflow-git-utilisé)
11. [Glossaire des concepts](#11-glossaire-des-concepts)

---

## 1. Le problème que ce projet résout

Dans une entreprise e-commerce, le service client reçoit des réclamations par messagerie sous plusieurs formes :
- des **notes vocales** expliquant un problème,
- des **photos** prouvant qu'un produit est endommagé,
- ou simplement du **texte**.

L'équipe support perd du temps à tout écouter, regarder, et chercher manuellement la bonne règle dans les CGV/FAQ pour savoir quoi répondre.

**SmartHelp IA** automatise cette première analyse : le client envoie son audio/image/texte à une API, et reçoit en retour :
- le texte transcrit (si audio),
- un diagnostic de l'image (si photo),
- la règle interne applicable (retrouvée automatiquement),
- un statut proposé pour le ticket (`Remboursable`, `À vérifier`, `Refusé`).

---

## 2. Vue d'ensemble de l'architecture

```
Client (app de messagerie)
      │  multipart/form-data (audio? / image? / texte?)
      ▼
POST /support-ticket
      │
      ├── audio fourni ? ──► ASR (Whisper) ──► texte transcrit ─┐
      ├── image fournie ? ──► Vision (ViT) ──► diagnostic image  │
      └── texte fourni ? ────────────────────────────────────────┤
                                                                   ▼
                                                    texte final (texte saisi
                                                    prioritaire, sinon transcrit)
                                                                   │
                                                                   ▼
                                                    RAG (recherche sémantique
                                                    dans les règles CGV/FAQ)
                                                                   │
                                                                   ▼
                                            Règle interne trouvée + statut proposé
                                                                   │
                                                                   ▼
                                                Réponse JSON structurée (TicketResponse)
```

Trois modules d'IA indépendants (ASR, Vision, RAG) alimentent un module d'orchestration (l'endpoint FastAPI), qui assemble la réponse finale et applique la logique métier de décision du statut.

**Principe suivi tout au long du projet : chaque module est développé, testé et validé isolément avant d'être branché à l'endpoint.** C'est pour ça que le code est découpé en plusieurs fichiers de service, plutôt que tout regroupé dans un seul.

---

## 3. Arborescence du projet

```
BRIEF_SMARTHELP_IA_FASTAPI/
│
├── app/
│   ├── main.py                  # point d'entrée FastAPI
│   ├── routes.py                 # l'endpoint POST /support-ticket (orchestration)
│   ├── config.py                 # lecture des variables d'environnement (.env)
│   ├── schemas.py                 # modèles Pydantic (TicketResponse, TicketStatus)
│   │
│   ├── documents/
│   │   └── faq_cgv.txt            # base de connaissances interne (règles CGV/FAQ)
│   │
│   └── services/
│       ├── audio_service.py       # ASR — transcription Whisper
│       ├── image_service.py       # Vision — classification ViT
│       ├── rag_service.py         # RAG — embeddings + recherche sémantique
│       └── ticket_service.py      # logique métier — décision du statut
│
├── tests/                          # tests (manuels et/ou automatisés)
│
├── .env                            # variables d'environnement (modèles, limites)
├── requirements.txt                # dépendances Python du projet
└── README.md                       # ce document
```

---

## 4. Installation et démarrage

### 4.1 Prérequis
- Python 3.10 ou supérieur
- `pip`
- Un terminal (Linux/Mac/WSL recommandé)

### 4.2 Étapes d'installation

```bash
# 1. Se placer à la racine du projet
cd BRIEF_SMARTHELP_IA_FASTAPI

# 2. Créer et activer un environnement virtuel
python -m venv env
source env/bin/activate      # Linux/Mac
# ou : env\Scripts\activate  # Windows

# 3. Installer toutes les dépendances
pip install -r requirements.txt
```

### 4.3 Configurer le fichier `.env`

Crée un fichier `.env` à la racine du projet (voir la [section 7](#7-variables-denvironnement-env) pour le contenu exact).

### 4.4 Lancer le serveur

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8002
```

Le serveur démarre sur `http://127.0.0.1:8002`.

### 4.5 Tester l'API via l'interface Swagger

FastAPI génère automatiquement une interface de test dans le navigateur :

```
http://127.0.0.1:8002/docs
```

Ouvre `POST /support-ticket`, clique sur **"Try it out"**, renseigne les champs (`audio`, `image`, et/ou `text`), puis **"Execute"**.

---

## 5. L'endpoint API : POST /support-ticket

### 5.1 Requête

- **Méthode** : `POST`
- **URL** : `/support-ticket`
- **Format** : `multipart/form-data`

| Champ | Type | Obligatoire | Description |
|---|---|---|---|
| `audio` | fichier (`.mp3`, `.wav`) | Non | Note vocale du client |
| `image` | fichier (`.png`, `.jpg`) | Non | Photo du produit |
| `text` | texte | Non | Description écrite du problème |

Tous les champs sont optionnels individuellement, mais au moins un devrait être fourni pour que la réponse soit utile.

### 5.2 Réponse (format `TicketResponse`)

```json
{
  "proposed_status": "Remboursable",
  "transcribed_text": "Bonjour, mon colis est arrivé cassé.",
  "image_diagnosis": "seashore, coast, seacoast, sea-coast",
  "matched_policy": "- Règle 1.1 (Casse / Dommage visible) : ..."
}
```

| Champ | Type | Description |
|---|---|---|
| `proposed_status` | `"Remboursable"` \| `"À vérifier"` \| `"Refusé"` | Statut proposé pour le ticket |
| `transcribed_text` | string ou `null` | Texte transcrit depuis l'audio (si fourni) |
| `image_diagnosis` | string ou `null` | Label de classification le plus probable de l'image (si fournie) |
| `matched_policy` | string ou `null` | Règle CGV/FAQ retrouvée par le RAG |

### 5.3 Erreurs possibles

| Code | Cas | Message |
|---|---|---|
| `400` | Fichier audio dont le type MIME n'est pas `audio/*` | "Le fichier audio n'est pas valide" |
| `400` | Fichier image dont le type MIME n'est pas `image/*` | "Le fichier image n'est pas valide" |
| `400` | Image dont la taille dépasse `MAX_FILE_SIZE_MB` | "Fichier trop lourd (X Mo). Limite : Y Mo." |
| `400` | Fichier image corrompu ou illisible | "Le fichier image est corrompu ou illisible" |
| `500` | Toute erreur interne imprévue | "Erreur interne inattendue : ..." |

---

## 6. Explication détaillée de chaque module

### 6.1 `app/schemas.py` — les modèles de données

Définit la forme exacte des données avec **Pydantic** :
- `TicketStatus` (`Enum`) : les 3 valeurs possibles du statut.
- `TicketResponse` (`BaseModel`) : la structure de la réponse JSON finale.

Garantit que l'API renvoie toujours un format prévisible et validé automatiquement.

### 6.2 `app/config.py` — configuration centralisée

Lit les variables du fichier `.env` (noms des modèles IA, limite de taille de fichier) via `python-dotenv`, pour que ces paramètres soient modifiables sans toucher au code.

### 6.3 `app/services/audio_service.py` — ASR (reconnaissance vocale)

- `get_whisper_pipeline()` : charge le modèle **Whisper** (`openai/whisper-small`) **une seule fois** en mémoire, grâce à `@lru_cache`. Recharger un modèle IA à chaque requête serait beaucoup trop lent — ce mécanisme garantit un chargement unique (pattern **Singleton**).
- `transcribe_audio(audio_bytes)` : envoie les octets audio au pipeline chargé, et retourne le texte transcrit.

### 6.4 `app/services/image_service.py` — Vision (classification d'image)

- `get_vision_pipeline()` : charge le modèle **ViT** (`google/vit-base-patch16-224`), même principe de cache unique que Whisper.
- `classify_image(image_bytes)` : convertit les octets binaires en image exploitable (`PIL.Image` via `io.BytesIO`), gère proprement les fichiers corrompus (lève une erreur claire plutôt que de planter), puis retourne la liste des labels prédits avec leurs scores de confiance.

### 6.5 `app/services/rag_service.py` — RAG (recherche documentaire)

Fonctionne en deux temps :

1. **Indexation** (`build_index`) : lit le document `app/documents/faq_cgv.txt`, le découpe en chunks (un chunk = une règle), transforme chaque chunk en vecteur numérique (embedding) via `sentence-transformers`, et met le tout en cache (`@lru_cache`) pour ne calculer les embeddings qu'une seule fois.
2. **Recherche** (`search`) : transforme la question du client en vecteur (avec le même modèle), calcule la **similarité cosinus** entre ce vecteur et chaque règle indexée, et retourne la règle la plus proche sémantiquement.

Le modèle d'embeddings utilisé est `paraphrase-multilingual-mpnet-base-v2` — un modèle multilingue, choisi après avoir constaté que le modèle anglais `all-MiniLM-L6-v2` donnait de mauvais résultats sur du texte français.

### 6.6 `app/services/ticket_service.py` — la logique métier

- `determine_status(matched_policy, image_diagnosis)` : applique les règles de décision suivantes pour choisir le statut final :

| Condition | Statut |
|---|---|
| La règle trouvée (`matched_policy`) mentionne le mot "Refusé" | `Refusé` |
| La règle trouvée mentionne "Remboursable" **et** une image a été fournie | `Remboursable` |
| Sinon | `À vérifier` |

### 6.7 `app/routes.py` — l'orchestration

C'est le chef d'orchestre : il reçoit la requête, valide chaque fichier, appelle chaque service dans l'ordre, assemble les résultats, détermine le statut, et retourne la réponse structurée. Le tout est enveloppé dans un `try/except` global pour garantir qu'aucune erreur imprévue ne remonte au client sous forme de plantage brut (voir section 9).

### 6.8 `app/main.py` — le point d'entrée

Crée l'instance `FastAPI()` et y branche les routes définies dans `routes.py` via `app.include_router(...)`.

---

## 7. Variables d'environnement (.env)

```env
WHISPER_MODEL=openai/whisper-small
VISION_MODEL=google/vit-base-patch16-224
EMBEDDING_MODEL=paraphrase-multilingual-mpnet-base-v2
MAX_FILE_SIZE_MB=5
```

| Variable | Rôle | Valeur par défaut |
|---|---|---|
| `WHISPER_MODEL` | Modèle Hugging Face utilisé pour l'ASR | `openai/whisper-small` |
| `VISION_MODEL` | Modèle Hugging Face utilisé pour la classification d'image | `google/vit-base-patch16-224` |
| `EMBEDDING_MODEL` | Modèle Hugging Face utilisé pour les embeddings du RAG | `paraphrase-multilingual-mpnet-base-v2` |
| `MAX_FILE_SIZE_MB` | Taille maximale autorisée pour une image uploadée (en Mo) | `5` |

Changer un modèle ne nécessite de modifier que cette valeur — aucun changement de code n'est nécessaire ailleurs.

---

## 8. Comment tester le projet

### 8.1 Via l'interface Swagger (`/docs`)

La méthode la plus simple : lance le serveur, va sur `http://127.0.0.1:8002/docs`, et teste directement dans le navigateur en uploadant de vrais fichiers.

### 8.2 Générer un fichier audio de test

Si tu n'as pas de fichier audio sous la main :

```bash
ffmpeg -f lavfi -i anullsrc=r=16000:cl=mono -t 3 test_audio.wav
```

Ou enregistrer un vrai message vocal depuis le terminal (Linux) :

```bash
arecord -f cd -d 5 -t wav ma_voix.wav
```

### 8.3 Tester chaque service isolément (sans passer par l'API)

Depuis la racine du projet, avec l'environnement virtuel activé :

```bash
python
```

```python
# Tester l'ASR
from app.services.audio_service import transcribe_audio
with open("ma_voix.wav", "rb") as f:
    audio_bytes = f.read()
print(transcribe_audio(audio_bytes))

# Tester le RAG
from app.services.rag_service import build_index, search
vectors, chunks = build_index("app/documents/faq_cgv.txt")
print(search("mon colis est arrivé cassé", vectors, chunks))
```

---

## 9. Limites connues et pistes d'amélioration

Cette section documente honnêtement les limites identifiées pendant le développement — reconnaître ces limites fait partie d'une documentation technique sérieuse.

### 9.1 Le modèle de vision (ViT) est générique, pas spécialisé

Le modèle utilisé (`google/vit-base-patch16-224`) est entraîné sur **ImageNet**, un jeu de données de 1000 catégories génériques (animaux, objets du quotidien, paysages...). Il ne sait **pas** identifier spécifiquement un "produit e-commerce endommagé" — une recherche de modèles spécialisés sur Hugging Face a montré que les modèles de détection de défauts existants sont presque tous spécialisés dans des domaines industriels très précis (semi-conducteurs, soudure, surfaces métalliques), et non transposables à des produits e-commerce variés.

**Conséquence concrète** : le champ `image_diagnosis` retourne un label générique (ex: "seashore" pour une photo qui n'a rien à voir avec un défaut produit), qui ne reflète pas un vrai diagnostic de conformité.

**Piste d'amélioration** : entraîner (fine-tuner) un modèle de classification sur un dataset annoté de photos de produits endommagés/conformes, propre à l'entreprise — hors du cadre de ce projet étudiant, mais nécessaire pour une vraie mise en production.

**Simplification adoptée** : la logique de décision du statut (`determine_status`) ne cherche pas à interpréter finement le label ViT — elle considère simplement qu'une image a été fournie et classifiée comme une "preuve visuelle" apportée par le client, et s'appuie surtout sur la règle CGV/FAQ retrouvée par le RAG pour la vraie décision.

### 9.2 Le RAG ne gère pas l'absence de règle pertinente (pas de seuil de confiance)

La fonction `search()` retourne **toujours** la règle la plus proche sémantiquement, même si aucune des règles disponibles ne correspond vraiment à la question posée. Il n'existe actuellement aucun seuil minimal de similarité en dessous duquel l'API répondrait "aucune règle trouvée".

**Exemple concret observé pendant les tests** : un message vocal de simple politesse ("Bonjour, j'espère que vous allez bien...") a quand même déclenché la Règle 1.1 (casse à la livraison) avec une confiance apparente, alors qu'aucune réclamation n'était formulée.

**Piste d'amélioration** : comparer le meilleur score de similarité cosinus obtenu à un seuil fixe (par exemple 0.35), et retourner `matched_policy = None` si aucun score ne le dépasse.

### 9.3 Choix du modèle d'embeddings pour le RAG

Le premier modèle testé (`all-MiniLM-L6-v2`) est un modèle principalement entraîné en anglais, ce qui produisait des résultats peu fiables sur les règles rédigées en français (des règles sans rapport sémantique remontaient parfois devant la bonne). Le passage à un modèle multilingue plus lourd (`paraphrase-multilingual-mpnet-base-v2`) a nettement amélioré la pertinence des résultats, au prix d'un temps de chargement et d'une empreinte mémoire plus importants (~1 Go contre ~470 Mo).

### 9.4 Validation du type de fichier basée sur le `content_type` déclaré

La vérification qu'un fichier est bien "audio" ou "image" repose sur le `content_type` déclaré par le client dans la requête — une information qui peut théoriquement être falsifiée (renommer un fichier, forcer un en-tête). Pour ce projet, cette vérification est jugée suffisante ; une version plus robuste en production vérifierait aussi le contenu binaire réel du fichier (ex: via la librairie `python-magic`).

---

## 10. Workflow Git utilisé

Le projet a été développé avec **Git Flow**, une branche `feature/...` par fonctionnalité :

| Branche | Contenu |
|---|---|
| `feature/support-ticket-endpoint` | Squelette de l'endpoint, réception et validation des fichiers |
| `feature/audio-transcription` | Service ASR (Whisper) |
| `feature/image-classification` | Service Vision (ViT) |
| `feature/rag-search` | Service RAG (indexation + recherche sémantique) |
| `feature/ticket-orchestration` | Logique de statut, réponse `TicketResponse`, robustesse (`try/except` global) |

Chaque fonctionnalité a été développée, testée isolément, puis fusionnée dans `develop` via `git flow feature finish` uniquement une fois validée.

---

## 11. Glossaire des concepts

| Terme | Explication simple |
|---|---|
| **ASR** (Automatic Speech Recognition) | Technologie qui transforme un signal audio (voix) en texte |
| **ViT** (Vision Transformer) | Modèle d'intelligence artificielle qui découpe une image en petits morceaux pour la classifier |
| **RAG** (Retrieval-Augmented Generation) | Technique qui consiste à retrouver un document pertinent dans une base de connaissances à partir du sens d'une question, plutôt que par simple recherche de mots-clés |
| **Embedding** | Représentation numérique (un vecteur de nombres) d'un texte, qui capture son sens |
| **Similarité cosinus** | Formule mathématique qui mesure à quel point deux vecteurs (donc deux textes) sont sémantiquement proches |
| **Singleton / `@lru_cache`** | Principe qui garantit qu'un objet coûteux à créer (ici, un modèle IA) n'est chargé en mémoire qu'une seule fois, puis réutilisé pour toutes les requêtes suivantes |
| **Pipeline (Hugging Face)** | Un objet prêt à l'emploi qui encapsule un modèle IA et simplifie son utilisation (une ligne de code pour transcrire, classifier, etc.) |
| **`multipart/form-data`** | Format de requête HTTP permettant d'envoyer à la fois des fichiers binaires et des champs texte dans une seule requête |
| **Pydantic** | Librairie Python qui valide automatiquement la forme des données (équivalent des serializers Django REST Framework) |
| **`UploadFile`** | Objet FastAPI représentant un fichier reçu, permettant de le lire (`.read()`) sans tout charger d'un bloc en mémoire |

---

## Configuration CORS

### Pourquoi utiliser CORS ?

Le frontend Angular et le backend FastAPI fonctionnent sur deux serveurs différents pendant le développement :

- Frontend Angular : `http://localhost:4200`
- Backend FastAPI : `http://127.0.0.1:8002`

Les navigateurs bloquent par défaut les requêtes provenant d'une origine différente pour des raisons de sécurité.  
CORS (*Cross-Origin Resource Sharing*) permet d'autoriser le frontend à communiquer avec l'API.

---

### Mise en place dans FastAPI

Le middleware CORS a été ajouté dans l'application FastAPI afin d'autoriser les requêtes provenant du frontend Angular.

Exemple de configuration :

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:4200"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


*Document rédigé dans le cadre du brief SmartHelp IA — projet de fin de parcours Web, Mobile & IA.*