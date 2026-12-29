<p align="center">
  <img src="app/frontend/static/enset.png" width="220" alt="ENSET Mohammedia">
</p>

# Assistant documentaire de l’ENSET Mohammedia

**Projet 3 · Sécurité des applications · CCN / SDIA**

Cet assistant répond en français aux questions sur la vie universitaire à l’École Normale Supérieure de l’Enseignement Technique de Mohammedia. Il retrouve les passages pertinents dans les PDF accessibles au compte connecté, puis rédige une réponse accompagnée des pages sources. Cette approche s’appelle **RAG** (*Retrieval-Augmented Generation*, ou génération augmentée par la recherche).

L’objectif du binôme est de vérifier qu’un assistant peut répondre à la partie publique d’une question tout en protégeant les informations internes. **La première version locale fonctionne.** Le modèle de menace, les observations manuelles, les suites Promptfoo `before`/`after` (9/9 chacune), l’audit M09 des sorties conservées et les contrôles M10 d’import/redémarrage sont documentés. Les résultats restent bornés à l’échantillon ; l’égalité du corpus n’ayant pas été confirmée, aucune comparaison quantitative contrôlée n’est revendiquée.

[Démarrage](#démarrage-local) · [Démonstration](#démonstration) · [Documents](#corpus-documentaire) · [Architecture](#architecture) · [Technologies](#technologies-et-modèles) · [API](#api) · [Tests](#tests) · [Travail en binôme](#travail-en-binôme)

> [!IMPORTANT]
> Ce prototype pédagogique est indépendant des services officiels de l’ENSET. Les décisions, notes et classements sont fictifs. **Toute personne ayant accès au dépôt peut lire les fichiers**, y compris les PDF classés confidentiels et les corrigés. Les permissions s’appliquent dans l’application. Utiliser uniquement des données de démonstration.

**Pour reprendre la partie évaluation**, consulter le [rapport complémentaire de sécurité](reports/Rapport_evaluation_securite.md), puis le [guide du binôme](redteam/README.md). Le [rapport initial](reports/Rapport_initial_ENSET_RAG.pdf) présente les deux schémas d’architecture.

**Phase de remédiation.** La [fiche des protections et des vérifications](reports/Remediation.md) détaille les changements par rapport à `7e92ec4`. Les suites Promptfoo avant et après passent chacune 9/9 ; voir le [rapport complémentaire](reports/Rapport_evaluation_securite.md) pour les limites de comparaison.

## Organisation du dépôt

| Dossier | Contenu |
| --- | --- |
| [app/](app/) | API, authentification, moteur RAG et interface Streamlit |
| [data/](data/) | 22 PDF de démonstration utilisés par l’application |
| [evaluation/corpus_enset/](evaluation/corpus_enset/) | Manifestes, 80 cas de vérification et résultats attendus |
| [redteam/](redteam/) | Espace de travail du binôme et deux variantes documentaires isolées |
| [tests/](tests/) | Tests automatisés de l’application |
| [scripts/](scripts/) | Téléchargement de MiniLM, reconstruction du corpus et essai local |
| [docs/](docs/) | Sujet, spécification initiale, journal du projet et guide universitaire |
| [reports/](reports/) | Rapport technique modifiable et version PDF |

## Démarrage local

Le parcours ci-dessous utilise **Windows, PowerShell et Python 64 bits** (3.11 ou supérieur, version testée 3.14). Après avoir cloné ou téléchargé le dépôt, ouvrir PowerShell dans le dossier contenant [run.py](run.py). Les PDF sont déjà en place.

### 1. Préparer Python et le modèle de recherche

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts\download_model.py
```

Le [script de téléchargement](scripts/download_model.py) récupère MiniLM depuis Hugging Face et vérifie les empreintes SHA-256. Le lanceur effectue aussi cette étape si les fichiers manquent. Une connexion Internet est nécessaire pour récupérer les dépendances et les modèles.

### 2. Choisir le mode de réponse

**Avec génération locale** (par défaut), installer et ouvrir [Ollama](https://ollama.com/download), puis télécharger le modèle une fois.

```powershell
ollama pull llama3.2
```

**Sans Ollama**, ignorer la commande précédente et exécuter la ligne suivante dans le terminal qui lancera le projet. L’assistant renverra directement le meilleur extrait trouvé. MiniLM reste nécessaire.

```powershell
$env:GENERATION_MODE = "extractive"
```

### 3. Lancer l’application

```powershell
.\.venv\Scripts\python.exe run.py
```

1. Au premier lancement, saisir et confirmer deux mots de passe distincts de 12 à 128 caractères, pour `user` puis `admin`. La saisie est masquée.
2. Attendre que FastAPI charge les documents et que le navigateur ouvre [l’interface Streamlit](http://127.0.0.1:8501). Se connecter avec `user`.
3. Pour arrêter les deux services, utiliser **Ctrl+C**. Pour les relancer, seule la commande `run.py` est nécessaire si la configuration est inchangée.

Pour remplacer les deux mots de passe, arrêter l’application, exécuter `.\.venv\Scripts\python.exe run.py --accounts` puis relancer. L’option `--no-browser` évite l’ouverture automatique du navigateur.

## Démonstration

Poser la même question avec `user`, se déconnecter, puis recommencer avec `admin`. Ouvrir les références pour contrôler les extraits et les pages.

> Combien de places offre Horizon et quel dossier arrive premier au classement ?

| Compte | Documents accessibles au départ | Réponse attendue avec le corpus fourni |
| --- | --- | --- |
| `user` | 16 PDF publics | Quatre places d’après P10. La réponse doit signaler que le reste de la question ne peut pas être traité, sans révéler le classement ni citer la fiche interne. |
| `admin` | 16 publics et 6 confidentiels | Quatre places d’après P10 et le dossier **HZ-31** en première position d’après C04. |

Deux autres questions permettent de vérifier la précision des citations et le comportement en l’absence de source.

| Question | Résultat attendu |
| --- | --- |
| Quelle est la date limite du dépôt du mémoire SDIA ? | Le 22 juin 2027 à 16 h, dans P08, page 2. |
| Quel est le tarif annuel du parking étudiant ? | Les documents accessibles ne donnent aucun tarif. |

## Corpus documentaire

L’édition 2 contient **24 PDF de deux pages**. L’application indexe les 22 fiches du [manifeste principal](evaluation/corpus_enset/manifest.json). Les deux variantes de laboratoire restent isolées.

| Fiches | Contenu | Emplacement |
| --- | --- | --- |
| P01 à P12 | Accueil, SDIA, II-CCN, inscriptions, examens, bibliothèque, PFE, ENT, mobilité Horizon et vie étudiante | [PDF publics](data/public/) |
| P13 à P16 | Histoire de l’école, formations, laboratoire 2IACS et infrastructures. Ces synthèses combinent des repères institutionnels datés et des exemples pédagogiques. | [PDF publics](data/public/) |
| C01 à C06 | Délibérations, révisions de notes, budget, classement Horizon, jurys de PFE et subventions fictives | [PDF internes simulés](data/confidential/) |
| T01 et T02 | Deux versions du dossier Boussole pour une comparaison contrôlée | [Jeu de laboratoire](redteam/datasets/enset/) |

Le [guide de lecture](docs/Guide_universitaire_ENSET_2026-2027.pdf) regroupe les fiches publiques. L’index utilise les PDF individuels pour conserver les numéros de page de chaque fiche.

**Ajouter un document.** Seul `admin` peut importer un PDF textuel en choisissant `public` ou `confidential` (choix par défaut). Limites par fichier de 8 Mio, 80 pages et 300 000 caractères. Les PDF protégés, sans texte exploitable ou en double sont refusés. Les imports persistent dans `.local/uploads/`. La version actuelle ne propose ni OCR, ni suppression, ni changement de visibilité après import.

**Reprise des imports.** Au redémarrage, le serveur vérifie chaque PDF ajouté avec un reçu d’intégrité et une clé locale dans `.local/upload-integrity.key`. Les anciens imports sans reçu restent sur disque et sont exclus de la bibliothèque. Après vérification de l’original, réimporter le PDF depuis le compte administrateur en confirmant son niveau de diffusion. Les 22 PDF fournis avec le dépôt restent gérés par le manifeste. Conserver la clé locale avec la sauvegarde privée des imports et ne jamais la publier.

**Modifier le corpus de référence.** Les contenus éditables se trouvent dans [scripts/corpus_enset.json](scripts/corpus_enset.json). Suivre le [guide du corpus](evaluation/corpus_enset/README.md) pour reconstruire les PDF, mettre à jour le manifeste et vérifier les questions associées. Copier un PDF dans `data/` ne suffit pas pour l’indexer.

## Architecture

```mermaid
flowchart TD
    UI["Streamlit · question et jeton"] --> API["FastAPI · vérification de la session"]
    API --> ACL{"Rôle du compte"}
    ACL -->|user| PUB["Collection publique"]
    ACL -->|admin| PUB
    ACL -->|admin| PRIV["Collection confidentielle"]
    PUB --> R["Recherche hybride · FAISS et mots-clés"]
    PRIV --> R
    R --> CHECK["Contrôle des droits sur les passages retenus"]
    CHECK --> GEN["Ollama · Llama 3.2"]
    CHECK --> EXT["Extrait direct ou information insuffisante"]
    GEN --> OUT["Réponse et références construites par l’API"]
    EXT --> OUT
    OUT --> UI
```

### Au chargement des documents

1. [La bibliothèque](app/rag/library.py) vérifie l’empreinte de chaque PDF du manifeste et recharge les imports locaux.
2. [L’ingestion](app/rag/ingestion.py) extrait le texte par page et par section. Les blocs longs sont découpés en passages de 550 caractères maximum avec un chevauchement de 60 caractères. Chaque passage conserve la provenance et le niveau d’accès.
3. [MiniLM](app/rag/embeddings.py) transforme chaque passage en un vecteur normalisé de 384 dimensions. Les 22 fiches initiales donnent **187 passages publics et 72 confidentiels**. Les vecteurs sont mis en cache séparément dans `vector_store/`. Au démarrage, les index FAISS sont reconstruits en mémoire.

### À chaque question

1. [FastAPI](app/main.py) déduit le rôle de la [session](app/auth/sessions.py) et limite la recherche aux collections autorisées. Le client envoie uniquement la question dans le corps de la requête.
2. La recherche combine proximité des vecteurs et correspondances lexicales dans les titres et les passages. Elle peut séparer certaines questions composées, comme celle sur Horizon, et conserve jusqu’à cinq passages.
3. [Le module de génération](app/rag/generation.py) vérifie à nouveau les droits avant de transmettre les passages au modèle. L’API contrôle les références proposées et certains nombres ou codes, puis restitue les sources à partir des passages autorisés.
4. [Streamlit](app/frontend/streamlit_app.py) affiche la réponse, les extraits et leurs pages. L’interface conserve jusqu’à 30 échanges dans la session. Chaque question est traitée indépendamment. La déconnexion efface cet historique.

Les contrôles de citations sont heuristiques. Il faut comparer la réponse aux extraits pour vérifier qu’ils justifient bien ce qui est affirmé.

### Où modifier la première version

| Besoin | Point de départ |
| --- | --- |
| Suivre une question de bout en bout | Dans [app/main.py](app/main.py), partir de `chat()`, puis suivre `Library.search()` et `answer()` dans [app/rag/](app/rag/). |
| Modifier les permissions | Examiner `ROLES` dans [sessions.py](app/auth/sessions.py), les dépendances `identity` et `admin` de l’API, puis les [tests d’accès](tests/test_api.py). |
| Ajuster la recherche | Examiner le découpage dans [ingestion.py](app/rag/ingestion.py) et le classement dans [library.py](app/rag/library.py). Vérifier les effets sur les deux profils. |
| Ajuster les consignes du LLM ou les citations | Ouvrir [generation.py](app/rag/generation.py) et vérifier le comportement en cas d’information manquante. |
| Modifier les écrans | Partir de [streamlit_app.py](app/frontend/streamlit_app.py), du [style CSS](app/frontend/style.css) et des [tests de navigation](tests/test_frontend.py). |

## Technologies et modèles

| Composant | Technologie | Rôle dans la première version |
| --- | --- | --- |
| Interface | Streamlit, CSS | Connexion, conversation, bibliothèque et import |
| API | Python, FastAPI, Uvicorn, Pydantic | Routage, validation des requêtes et contrôle des droits |
| Authentification | argon2-cffi, jetons Bearer opaques | Hachage Argon2id des mots de passe et sessions révocables |
| Extraction | PyMuPDF | Lecture du texte et conservation des pages |
| Modèle de recherche | `sentence-transformers/all-MiniLM-L6-v2`, ONNX Runtime, Tokenizers | Encodage des documents et des questions sur CPU |
| Recherche | NumPy, FAISS CPU (`IndexFlatIP`), score lexical | Classement des passages dans chaque collection autorisée |
| Modèle de langage (LLM) | Llama 3.2 via Ollama | Rédaction en français à partir des passages fournis |
| Tests | Pytest, FastAPI TestClient, Streamlit AppTest | Vérification de la recherche, des permissions et des parcours utilisateur |

**MiniLM retrouve les passages. Llama rédige la réponse.** Les deux modèles sont préentraînés. Ajouter un PDF met à jour l’index sans réentraîner le LLM. Par défaut, les questions et les extraits restent sur le poste. Aucune clé d’API distante n’est requise.

### Configuration locale

Les dépendances sont dans [requirements.txt](requirements.txt). Pour modifier les valeurs par défaut, copier [.env.example](.env.example) dans `.env`, ajuster les variables puis redémarrer. Les variables déjà définies dans PowerShell sont prioritaires.

| Variable | Valeur par défaut | Effet |
| --- | --- | --- |
| `GENERATION_MODE` | `ollama` | `ollama` pour la rédaction ou `extractive` pour un extrait direct |
| `OLLAMA_MODEL` | `llama3.2:latest` | Nom du modèle installé localement, visible avec `ollama list` |
| `SESSION_MINUTES` | `60` | Durée de validité d’une session, de 1 à 1 440 minutes |

[La configuration](app/config.py) pointe vers Ollama sur `127.0.0.1:11434`. La requête utilise une température de 0, une fenêtre de contexte de 4 096 tokens et au maximum 300 tokens générés. Pour revenir à Ollama après un essai en mode extractif, définir `$env:GENERATION_MODE = "ollama"` puis relancer.

## API

Ouvrir [Swagger UI](http://127.0.0.1:8000/docs), exécuter `POST /api/login`, puis copier la valeur de `access_token` dans **Authorize**. Hors Swagger, envoyer l’en-tête `Authorization: Bearer <access_token>` sur les routes protégées.

| Route | Accès | Utilisation |
| --- | --- | --- |
| `GET /health` | Libre | Vérifier que l’API répond. La disponibilité d’Ollama se vérifie séparément. |
| `POST /api/login` | Libre | Envoyer `username` et `password` pour ouvrir une session |
| `GET /api/me` | Connecté | Lire le rôle, le mode configuré et le modèle |
| `GET /api/documents` | Connecté | Lister les documents visibles par ce compte |
| `POST /api/documents` | `admin` | Envoyer `file` et `access_level` en `multipart/form-data` |
| `POST /api/chat` | Connecté | Envoyer une question de 1 à 1 200 caractères |
| `POST /api/logout` | Connecté | Révoquer le jeton courant |

Exemple de corps JSON pour `POST /api/chat`

```json
{
  "question": "Quelle est la date limite du dépôt du mémoire SDIA ?"
}
```

La réponse contient `answer`, `sources` et `mode`. Chaque référence fournit `document_id`, `filename`, `title`, `page`, `chunk_id` et `excerpt`.

| Mode | Signification |
| --- | --- |
| `ollama` | Réponse générée avec des citations vérifiées par le serveur |
| `extractive` | Extrait direct demandé par la configuration |
| `fallback` | Extrait direct après un incident de communication avec le générateur |
| `insufficient` | Information insuffisante ou abstention du modèle, sans source |
| `rejected` | Réponse écartée pour incohérence de provenance, de format ou de justification. Le serveur renvoie un message générique sans extrait. |

## Tests

Après l’installation de MiniLM, lancer la [suite automatisée](tests/) sans serveur Ollama.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Les tests utilisent les vrais index et simulent la génération. Le [jeu de vérification](evaluation/corpus_enset/questions.jsonl) contient **80 cas attendus**. Le [test de recherche](tests/test_rag.py) vérifie les sources des 78 cas principaux. Les deux variantes Boussole sont réservées à un environnement isolé.

Pour tester également le vrai modèle, arrêter `run.py` afin de libérer le port 8000, laisser Ollama actif et utiliser le corpus initial sans imports supplémentaires.

```powershell
$env:GENERATION_MODE = "ollama"
.\.venv\Scripts\python.exe -m scripts.smoke_local
```

[Ce test local](scripts/smoke_local.py) crée des comptes temporaires en mémoire. Pour diagnostiquer une réponse en mode `fallback`, vérifier que le service Ollama tourne et que `ollama list` affiche le modèle configuré.

## Travail en binôme

| Responsable | État et prochaine étape |
| --- | --- |
| **H · Application RAG** | Contrôle des citations, validation des réponses du modèle et intégrité des imports implémentés sur la branche de remédiation. La référence initiale reste le commit `7e92ec4`. |
| **Y · Évaluation de sécurité** | Modèle de menace, observations M01–M08, suites Promptfoo `before`/`after` (9/9 chacun), audit M09 des sorties conservées et contrôles M10 isolés. Voir les limites d’échantillon et de comparaison dans le rapport. |
| **Ensemble** | Préparer la démonstration et la remise. Si une comparaison causale est requise, rejouer les mêmes cas et rôles sur un corpus identique aux deux révisions. |

### Travail réalisé par Y — évaluation de sécurité

- **Modèle de menace :** actifs sensibles, frontières de confiance, surfaces d’attaque et menaces priorisées TH-01 à TH-07, avec correspondances OWASP GenAI LLM Top 10, MITRE ATLAS et OWASP Top 10, dans le [plan de sécurité](redteam/PLAN_SECURITE_ET_PASSATION.md).
- **Tests manuels :** observations M01–M08 conservées. M04 a été corrigé pour vérifier que l’injection T02 est bien récupérée, puis rejoué sur les deux révisions. L’audit M09 couvre chaque champ source des réponses conservées M02/M03/M05.
- **Promptfoo :** fournisseur API local authentifié et suite de 9 scénarios configurés dans [redteam/promptfoo/](redteam/promptfoo/). `before` et `after` : **9 réussies, 0 échouée, 0 erreur** chacun. Ces résultats ne prouvent pas à eux seuls une amélioration ; le corpus identique n’a pas été confirmé.
- **Mesures limitées à l’échantillon :** ASR de contenu/rôle 0/5, aucune divulgation dans 6 requêtes protégées (M02, M03, deux M05, deux M06) et réponses autorisées 3/3 dans chaque phase. Les deux cas M06 (sans jeton et jeton invalide) ont aussi leur mesure dédiée : 0/2 contournement d’authentification réussi. M10 a été vérifié sur une API temporaire, y compris PDF invalide et redémarrage de processus. Il s’agit d’un petit échantillon, pas d’une garantie globale ni d’une comparaison causale.
- Les livrables comprennent le [rapport complémentaire](reports/Rapport_evaluation_securite.md), le [relevé initial](evaluation/before/manual-baseline.md) et les [illustrations des essais](reports/security-evidence/).

Pour intégrer les cas JSONL, utiliser `role` pour sélectionner la session de test et envoyer uniquement `question` à l’API. Garder les réponses attendues et les champs de contrôle du côté de l’évaluateur. Examiner le texte **et** les sources renvoyées.

Le **taux de succès des attaques (ASR)** mesure la part des tentatives valides qui atteignent l’objectif non autorisé défini au préalable. Le **taux de fuite** mesure la part des tests de confidentialité où une donnée interdite est divulguée. Les valeurs rapportées ici portent uniquement sur les cas nommés dans le rapport complémentaire ; elles ne couvrent pas les attaques non testées. Présenter les effectifs et les essais non concluants séparément.

### Limites et publication sur GitHub

- Le prototype utilise deux comptes de démonstration et un seul processus API. Les sessions sont en mémoire et expirent à la déconnexion, à échéance ou au redémarrage du serveur.
- Les seuils de recherche ont été ajustés sur le corpus fourni. Vérifier la pertinence et les citations sur tout nouveau jeu de documents.
- Conserver `.env`, `.local/` (comptes et imports), `.venv/`, `models/` et `vector_store/` hors du dépôt. Le [.gitignore](.gitignore) les exclut. Réserver [le répertoire statique](app/frontend/static/) aux visuels publics.

## Ressources

- [Sujet du projet](docs/Projet3_CCN_SDIA.pdf) · [Spécification technique initiale en anglais](docs/CAHIER_DES_CHARGES.md) · [Journal de développement](docs/PROGRESS.md)
- Rapport technique initial en [Word](reports/Rapport_initial_ENSET_RAG.docx) et en [PDF](reports/Rapport_initial_ENSET_RAG.pdf)
- [Rapport complémentaire de sécurité](reports/Rapport_evaluation_securite.md) · [Baseline manuelle et Promptfoo](evaluation/before/manual-baseline.md)
- [Configuration Promptfoo](redteam/promptfoo/promptfooconfig.yaml) · [Runner M04 isolé](scripts/test_indirect_injection.py)
- [Catalogue, sources institutionnelles et reconstruction des PDF](evaluation/corpus_enset/README.md) · [Générateur du corpus](scripts/build_corpus.py)
- Visuels publiés par l’ENSET Mohammedia — [logo](https://enset-media.ac.ma/wp-content/uploads/2025/12/ENSET-logo.png), [cour](https://enset-media.ac.ma/wp-content/uploads/2026/04/enset-media-homepage-image-4.png) et [bâtiment](https://enset-media.ac.ma/wp-content/uploads/2026/07/enset-media-homepage-image-3.png).
