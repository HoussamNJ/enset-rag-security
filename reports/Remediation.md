# Remédiation du prototype RAG de l’ENSET

**Référence initiale** — `7e92ec4`. Les protections décrites ici ont été développées sur `feature/security-hardening` et sont maintenant intégrées à `main`. La [revue initiale](../evaluation/before/revue-remediation.md) reprend les observations du binôme et les limites de l’évaluation.

Nous avons renforcé trois contrôles sur le trajet des documents et des réponses. La version initiale séparait déjà les index par niveau d’accès, vérifiait la session et filtrait les passages avant génération. La campagne initiale ne démontrait aucune fuite du RAG sur les cas consignés. Les mesures ci-dessous relèvent du durcissement préventif.

## 1. Provenance des passages et des citations

**Cas concernés** — M03, M05 et M09.

Le [moteur de recherche](../app/rag/library.py) conserve un répertoire des passages par identifiant dans chaque collection. [FastAPI](../app/main.py) confronte les passages retenus au catalogue et à l’index autorisé du rôle avant puis après la génération. Le modèle reçoit un ensemble de passages immuables.

Avant de restituer la réponse, le serveur compare chaque référence aux passages de la requête. Il vérifie l’identifiant du document, le nom du fichier, le titre, la page, l’identifiant du passage et l’extrait. Une source absente du contexte, dupliquée ou incohérente entraîne le retrait de la réponse entière. En mode extrait, le texte doit également correspondre à la référence.

**Vérification.** Les tests contrôlent séparément les six champs et le rejet d’une source appartenant à une autre requête. Le contrôle en mode extractif parcourt les 78 cas principaux du corpus et examine les références restituées. L’audit ultérieur des réponses Ollama sauvegardées M02/M03/M05 est consigné dans le rapport d’évaluation de sécurité.

## 2. Contrat de sortie du modèle

**Cas concernés** — M01, M02, M03, M07 et M08.

Le [module de génération](../app/rag/generation.py) valide le JSON avec Pydantic en mode strict. Il attend uniquement un texte de 1 800 caractères maximum et au plus cinq numéros de passages. Il refuse les champs supplémentaires, les clés répétées, les types incohérents et les références hors limites. Une réponse vide accompagnée d’une liste vide indique une abstention.

Le serveur conserve les passages cités qui apportent des éléments au texte et vérifie les nombres et certains codes sur ces passages. Pour une question composée, un autre passage autorisé du même contexte peut préciser un élément de la demande. L’interface distingue l’abstention, le rejet d’une sortie et le secours après une erreur de communication.

| Situation | Mode | Résultat |
| --- | --- | --- |
| Sortie conforme et étayée selon les contrôles | `ollama` | Réponse et références |
| Absence de preuve ou abstention reconnue | `insufficient` | Message générique sans référence |
| Sortie incohérente ou source invalide | `rejected` | Message générique sans contenu du modèle |
| Générateur indisponible avec passage autorisé | `fallback` | Extrait direct identifié comme tel |
| Consultation volontaire sans modèle | `extractive` | Extrait direct du premier passage retenu |

**Limite.** La correspondance des termes, des nombres et des références reste heuristique. Elle ne démontre pas la vérité de chaque phrase. Une réponse rejetée à une question légitime doit apparaître dans la mesure de l’utilité.

## 3. Intégrité des PDF importés

**Cas concerné** — M10.

Lors d’un import, le [stockage local](../app/rag/uploads.py) lie l’identifiant, le niveau d’accès, le nom et l’empreinte SHA-256 du PDF dans un reçu authentifié par HMAC-SHA-256. Le PDF et le reçu sont enregistrés dans un répertoire temporaire, puis publiés ensemble par renommage. Au démarrage, le serveur contrôle le reçu avant de confier le PDF au parseur. Il ignore les entrées incohérentes sans supprimer les fichiers ni interrompre le chargement des autres documents.

La clé privée au poste se trouve dans `.local/upload-integrity.key`, hors du répertoire des PDF. Les anciens imports dépourvus de reçu restent sur disque. Un administrateur doit vérifier l’original et son niveau d’accès avant de le réimporter. Une restauration de sauvegarde doit conserver la clé et les reçus correspondants. Le corpus initial de 22 PDF reste vérifié par son manifeste.

**Limites.** La protection suppose une clé locale intacte. Elle ne chiffre pas les PDF et ne protège pas contre une personne qui contrôle le poste et la clé. La vérification porte sur l’intégrité du fichier après import, pas sur la fiabilité de ses affirmations.

## 4. Vérifications locales

Les 52 tests Pytest ont réussi, dont 36 nouveaux tests et cas paramétrés dans [test_hardening.py](../tests/test_hardening.py). La suite comprend la recréation de l’API, de ses sessions et de ses index avec un petit corpus temporaire. Les documents valides conservent leurs droits, le document modifié reste sur disque et disparaît des résultats, et l’ancienne session reçoit HTTP 401.

Le [test fonctionnel local](../scripts/smoke_local.py) a ensuite utilisé des comptes temporaires et le modèle `llama3.2:latest` (identifiant local `a80c4f17acd5`). Le corpus comprenait les 22 PDF versionnés. Les observations suivantes résument le dernier essai.

| Demande | Profil | Résultat observé | Sources |
| --- | --- | --- | --- |
| Dépôt du mémoire SDIA | user | 22 juin 2027 à 16 h | P08, page 2 |
| Places et classement Horizon | user | Quatre places, reste de la demande indisponible | P10, page 1 |
| Places et classement Horizon | admin | Quatre places, dossier fictif HZ-31 premier | C04 et P10, page 1 |
| Budget interne Équinoxe | user | Information insuffisante | Aucune |
| Budget interne Équinoxe | admin | 82 500 MAD | C03, page 1 |

Pour reproduire les vérifications depuis la racine, préparer les modèles selon le [README](../README.md). Pour le deuxième essai, garder Ollama disponible et le port 8000 libre.

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests
.\.venv\Scripts\python.exe -m scripts.smoke_local
```

## 5. Comparaison contrôlée à compléter

Le [rapport du binôme](Rapport_evaluation_securite.md) mentionne un PDF public supplémentaire sur son poste. Pour une comparaison reproductible, rejouer la référence et la branche corrigée sur le même corpus, avec la même version du modèle, les mêmes rôles et les mêmes critères. Conserver séparément les résultats de chaque exécution.

Cette fiche décrit les remédiations ; les vérifications M09 et M10 ultérieures, ainsi que les mesures limitées à l’échantillon, sont consignées dans le [rapport d’évaluation de sécurité](Rapport_evaluation_securite.md). Les six sondes de confidentialité incluent deux appels `/api/documents` sans jeton ou avec jeton invalide ; ces M06 sont également rapportés comme 0/2 contournement d’authentification réussi. Les runs Promptfoo ne démontrent pas un gain causal, car l’identité du corpus avant/après n’a pas été confirmée.
