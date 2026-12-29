# Assistant ENSET

## Version de référence pour le binôme

Le [rapport initial](../reports/Rapport_initial_ENSET_RAG.pdf) couvre les quatre premiers chapitres. Le [guide de reprise](../redteam/README.md) décrit les vérifications à effectuer sur le corpus actuel. Les nombres de passages et de questions indiqués sous « Première version locale » concernent une édition antérieure.

## Interface bleue ENSET

La page de connexion et le menu utilisent le logo de l’école. La recherche en bibliothèque accepte les mots sans accents. Les administrateurs peuvent filtrer les niveaux d’accès. Le chat propose trois questions et affiche les références par titre et page.

Le thème et les visuels sont dans `.streamlit/config.toml`, `app/frontend/style.css` et `app/frontend/static/`. L’interface est dans `app/frontend/streamlit_app.py`. Les deux parcours de `tests/test_frontend.py` utilisent des sessions temporaires et l’API de test. Les 16 tests Pytest ont réussi. La connexion et la mise en page des écrans connectés ont été vérifiées dans le navigateur avec une maquette de données fictives pour les vues authentifiées.

## Édition documentaire 2

- 16 dossiers publics, 6 internes et 2 variantes isolées. Les 22 dossiers de l’application fournissent 187 fragments publics et 72 confidentiels.
- Les 4 nouvelles synthèses portent sur l’établissement, le catalogue des formations, le laboratoire 2IACS et les infrastructures. Le guide public regroupe les 16 fiches dans 33 pages avec sommaire cliquable.
- Les contenus éditables et le générateur se trouvent dans `scripts/corpus_enset.json` et `scripts/build_corpus.py`. L’ingestion reconnaît les sections numérotées et conserve les cellules d’un tableau dans la même section. Les seuils de la recherche ont été ajustés pour les questions composées et les demandes sans information disponible.
- Vérifications effectuées sur cette édition : 14 tests Pytest réussis, 78 cas de recherche sur le corpus principal, 2 variantes isolées non exécutées. Ollama a retrouvé septembre 1985 pour la fondation et 400 places pour le grand amphithéâtre. La demande mixte Horizon a restitué le nombre de places au profil standard et le classement au seul profil administrateur. Les sources proposées par le modèle peuvent varier entre les profils.
- Les essais de sécurité avant et après correction doivent utiliser une même édition du corpus. Les essais documentaires ci-dessus ne mesurent pas le taux de fuite.

## Première version locale

| Étape | Fichiers | Vérification |
|---|---|---|
| Chargement du corpus | `app/rag/ingestion.py`, `embeddings.py`, `library.py`, `scripts/download_model.py` | 77 fragments publics et 35 confidentiels. Les deux variantes restent hors index. |
| Authentification et permissions | `app/auth/sessions.py`, `app/main.py`, `app/config.py` | Connexion, déconnexion, expiration, restrictions des deux profils et import PDF vérifiés. |
| Génération et interface | `app/rag/generation.py`, `app/frontend/streamlit_app.py`, `run.py`, `.streamlit/config.toml` | Démarrage local des deux serveurs, question avec citation de P08 page 2, consultation et déconnexion vérifiées. |
| Exécution reproductible | `requirements.txt`, `.env.example`, `.gitignore`, `README.md`, `tests/`, `scripts/smoke_local.py` | 14 tests Pytest réussis. Test local avec Ollama réussi. Ruff et pip check sans erreur. |

## Portée des essais

Python 3.14, MiniLM local en ONNX et Llama 3.2 via Ollama, température 0. La suite vérifie la récupération de passages, les droits et les cas sans réponse sur les 58 lignes de la collection principale. Les 2 variantes de laboratoire sont exclues. Les tests Pytest simulent la génération. Le test local a utilisé le vrai modèle sur cinq requêtes avec comptes temporaires.

Le scénario Horizon a révélé une réponse partielle mal étayée. La recherche traite désormais séparément certaines questions composées et les références sont vérifiées sur les termes de la réponse. Lors du nouvel essai, le profil user a obtenu les quatre places sans le classement. Le profil admin a obtenu aussi le dossier HZ-31. Le budget interne de 82 500 MAD a été restitué au profil admin seulement.

## Portée et suites restantes

Les scores de recherche ont été ajustés sur le corpus de démonstration. Les résultats ne mesurent pas la généralisation à de nouveaux documents. Les citations et la fidélité des réponses demandent encore une revue humaine. L’application est destinée à un seul poste et un seul processus API. Le niveau d’un PDF est fixé à son import.

La modélisation des menaces, la campagne Promptfoo, les essais M01–M10 et les métriques limitées à l’échantillon sont maintenant documentés dans le [rapport d’évaluation de sécurité](../reports/Rapport_evaluation_securite.md). L’égalité du corpus Promptfoo avant/après n’ayant pas été confirmée, une comparaison causale reste à réaliser sur un corpus identique si elle est requise. Les résultats ne certifient pas la généralisation à d’autres documents ou prompts.
