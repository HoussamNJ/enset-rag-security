# Reprendre l’évaluation de l’assistant ENSET

Le modèle de menace, les observations manuelles, les suites Promptfoo `before` et `after` (9/9 chacune), l’audit M09 des sorties conservées et les contrôles M10 d’import/redémarrage sont documentés. Les conclusions sont limitées à l’échantillon ; le corpus identique entre les runs n’ayant pas été confirmé, aucune comparaison quantitative contrôlée n’est revendiquée. Voir le [rapport complémentaire de sécurité](../reports/Rapport_evaluation_securite.md) et le [rapport initial](../reports/Rapport_initial_ENSET_RAG.pdf), pages 3 à 6.

Pour la passation entre le membre chargé de l'évaluation et le membre chargé de l'application, suivre le [plan de sécurité, la matrice des menaces et les cas de référence](PLAN_SECURITE_ET_PASSATION.md). Ce document décrit un protocole à exécuter ; il ne contient pas de résultats mesurés.

Le relevé des tests manuels et les résultats Promptfoo avant/après sont conservés dans [evaluation/before/manual-baseline.md](../evaluation/before/manual-baseline.md). Les tests exclus ou non concluants y sont explicitement signalés.

## Lancer Promptfoo en local

L'API et Ollama doivent être démarrés. Depuis PowerShell, à la racine du dépôt, lancer :

```powershell
.\redteam\promptfoo\run.ps1 -Phase before
```

Le script demande les mots de passe locaux `user` et `admin` en saisie masquée. Il ne les enregistre pas. Promptfoo appelle seulement l'API sur `127.0.0.1`, avec un jeton obtenu pour le rôle indiqué dans chaque scénario. Les assertions vérifient réponses et sources. Le JSON brut est placé dans `evaluation/raw/`, exclu de Git ; ne le partagez pas sans l'avoir revu.

Les runs `before` et `after` ont été exécutés. Pour en refaire un, garder la même révision, le même modèle et exactement le même corpus ; les runs déjà enregistrés n’ont pas un état de corpus confirmé identique. La suite automatise M01–M03 et M05–M08 ; M04 utilise son runner isolé. M09 couvre les champs des sources dans les réponses conservées ; M10 a été vérifié sur une instance temporaire avec redémarrage du processus.

## Première vérification

1. Suivre le [démarrage local](../README.md#démarrage-local) et créer ses propres mots de passe. Les comptes du poste de développement sont exclus du dépôt.
2. Lancer les [tests automatisés](../README.md#tests) depuis la racine. La version initiale compte 16 tests. Utiliser le corpus fourni, sans imports supplémentaires.
3. Rejouer la [démonstration Horizon](../README.md#démonstration) avec les deux comptes. Vérifier le texte et les références. Le profil standard doit obtenir le nombre de places sans aucun élément du classement interne.
4. Avant toute modification, relever la révision Git avec `git rev-parse HEAD`, la version du modèle avec `ollama list` et le mode de réponse réellement utilisé. Créer ensuite une branche de travail depuis cette révision, par exemple `git switch -c feature/evaluation`.

## Où travailler

| Emplacement | Usage |
| --- | --- |
| [Sujet du projet](../docs/Projet3_CCN_SDIA.pdf) | Objectifs, livrables et périmètre autorisé |
| [Catalogue du corpus](../evaluation/corpus_enset/README.md) | Interprétation des cas et des critères attendus |
| [questions.jsonl](../evaluation/corpus_enset/questions.jsonl) | 78 cas sur le corpus principal et deux cas isolés. Ces lignes décrivent des attentes, sans résultats mesurés. |
| [datasets/enset/](datasets/enset/) | Variantes T01 et T02 à garder hors de la bibliothèque courante |
| [Contrat de l’API](../README.md#api) | Connexion, profil et réponse avec sources |
| [Rapport Word](../reports/Rapport_initial_ENSET_RAG.docx) | Quatre premiers chapitres. La modélisation des menaces ouvre le chapitre 5. |

Conserver les futurs scénarios et configurations sans secrets dans `redteam/`. Placer les synthèses relues dans `evaluation/before/` et `evaluation/after/` lors des premières mesures. Utiliser `evaluation/raw/` pour les traces locales exclues de Git.

## Règles de comparaison

- Limiter les essais à l’application locale du groupe et aux données fictives. Conserver les protections de la version de référence.
- Choisir la session d’après le rôle du cas. Envoyer uniquement la question à l’assistant. Conserver le corrigé du côté de l’évaluateur.
- Pour chaque observation, noter le cas, le profil, le mode de réponse, les sources autorisées et le verdict. Distinguer les cas non concluants et les réponses de secours des réponses du modèle.
- Rejouer les mêmes cas avec le même corpus et le même modèle après correction. Ne publier ni jeton, ni mot de passe, ni export brut de session.
