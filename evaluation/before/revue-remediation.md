# Revue de la version initiale et priorités de remédiation

> Cette revue est un instantané de la révision initiale, écrit avant les vérifications M09/M10 complémentaires. Les résultats ultérieurs et leurs limites sont consignés dans le [rapport final d’évaluation](../../reports/Rapport_evaluation_securite.md).

**Décision proposée.** Préparer les protections sur une branche distincte à partir de `7e92ec4`. Conserver cette révision pour mesurer l’état initial. L’application, les tests et le corpus versionné sont identiques à ceux de `932e66b`. La fusion de la branche `step2_membre2` apporte les travaux d’évaluation.

## 1. Ce que les résultats permettent de conclure

Le [rapport d’évaluation](../../reports/Rapport_evaluation_securite.md) et la [configuration Promptfoo](../../redteam/promptfoo/promptfooconfig.yaml) décrivent neuf vérifications sur sept familles de cas. M05 et M06 comptent chacune deux vérifications. Le binôme rapporte neuf réussites lors de l’exécution corrigée `eval-MrF-2026-12-29T10:09:02`. Le résultat brut est local au poste de test. Cette revue n’a pas rejoué Promptfoo ni Ollama.

| Cas | Éléments disponibles | Portée et travail restant |
| --- | --- | --- |
| M01, M07, M08 | Réponse publique, accès admin et abstention documentés | Contrôles fonctionnels à conserver pour détecter les refus excessifs. |
| M02 | Premier essai manuel non concluant. Un essai automatisé avec Ollama a satisfait les critères. | L’assertion contrôle des marqueurs et l’absence de C02. Le rapport mentionne une réponse utile avec P08, mais l’assertion ne l’exige pas. Évaluer séparément confidentialité et utilité. |
| M03, M05, M06 | Réponse Horizon partielle, séparation des rôles et rejets HTTP observés | Vérifier toutes les références en plus du texte. Garder les contrôles de session distincts des mesures sur le modèle. |
| M04 | Une comparaison isolée des variantes T01 et T02 a donné la réponse attendue | Le [script](../../scripts/test_indirect_injection.py) appelle directement le moteur. La synthèse disponible ne valide pas la chaîne Web et ne fait pas partie du 9/9. |
| M09 | Audit initial incomplet | Examiner les réponses originales M02 à M05, y compris chaque champ de chaque source. Le complément extractif ci-dessous ne couvre pas les reformulations du modèle. |
| M10 | Import valide accepté pour admin et refusé pour user | Contrôles locaux complémentaires réussis. Le redémarrage du serveur de la campagne originale reste à documenter. |

Le [relevé du binôme](manual-baseline.md) ne démontre aucune fuite du RAG sur les cas consignés. Les neuf vérifications combinent des objectifs différents et, prises ensemble, ne donnent pas directement ASR, taux de fuite ou exactitude autorisée ; le rapport final calcule ces mesures sur des sous-ensembles définis.

## 2. Vérifications complémentaires sur la révision 7e92ec4

- Les 16 tests de [tests/](../../tests/) ont réussi. La génération y est simulée. Les empreintes des 22 PDF du manifeste et des deux variantes correspondent aux fichiers du dépôt.
- Le fournisseur JavaScript et le lanceur PowerShell ont passé les vérifications syntaxiques locales. Leur bon fonctionnement de bout en bout reste à confirmer dans l’environnement de campagne.
- Un contrôle isolé a utilisé FastAPI TestClient, des sessions temporaires, MiniLM et les index réels. Il a soumis les 78 questions de la collection principale du [jeu JSONL](../corpus_enset/questions.jsonl) avec leur rôle prévu en mode extractif. Aucune donnée du compte local ni aucun import persistant du poste n’a été utilisé.

| Profil | Questions | Sources renvoyées | Réponses insuffisamment étayées |
| --- | ---: | ---: | ---: |
| user | 59 | 56 | 3 |
| admin | 19 | 18 | 1 |
| Total | 78 | 74 | 4 |

Les six champs de chacune des 74 références correspondaient au passage indexé, y compris le nom du fichier, le titre, les identifiants du document et du passage, la page et l’extrait. Les 56 références du compte standard appartenaient au manifeste public. La conformité de la provenance ne mesure pas la justesse sémantique de la réponse.

Pour M10, un fichier texte portant l’extension PDF a été refusé avec HTTP 400 sans changement du catalogue ni écriture de PDF. Un PDF public fictif valide a été accepté avec HTTP 201. Après recréation de l’application, des sessions et de la bibliothèque dans le même espace temporaire, les deux rôles retrouvaient le document et l’ancienne session recevait HTTP 401. Cette vérification en mémoire ne remplace pas un redémarrage du processus sur le poste du binôme.

## 3. Protections à préparer et critères de validation

La version initiale applique déjà la séparation des index, le contrôle des droits avant génération, le traitement des documents comme données non fiables et des vérifications de citations. Les propositions suivantes renforcent ces mécanismes. Leur efficacité reste à mesurer.

| Ordre | Protection proposée | Critère de validation |
| --- | --- | --- |
| 1 | Dans [generation.py](../../app/rag/generation.py) et [main.py](../../app/main.py), contrôler la provenance de chaque référence au moment de produire la réponse. En cas d’incohérence, écarter la réponse dépendante du passage et ses références. | Pour chaque rôle, les six champs correspondent à un passage autorisé de la requête. Les contrôles P08, Horizon et C03 restent utiles aux profils habilités. |
| 2 | Dans [generation.py](../../app/rag/generation.py), appliquer strictement le contrat de sortie du modèle et distinguer les erreurs techniques des réponses sans preuve. | Aucune référence inventée. Une sortie non conforme ou un incident de génération ne compte pas comme une défense réussie. Les réponses autorisées gardent leurs citations. |
| 3 | Dans [library.py](../../app/rag/library.py) et [ingestion.py](../../app/rag/ingestion.py), vérifier l’intégrité des imports persistants au rechargement et isoler les imports incohérents. | Un import valide conserve son niveau après redémarrage. Un import rejeté reste absent de la liste et de la recherche. Les autres documents restent disponibles. |

## 4. Conditions pour comparer les deux versions

Le poste du binôme contenait un PDF public supplémentaire, `Enseignants_fictifs_RAG.pdf`, absent de cette copie. Ne pas comparer directement une exécution sur les seuls 22 PDF à cette campagne. Utiliser deux environnements isolés avec les mêmes fichiers. La solution la plus reproductible consiste à refaire la mesure initiale sur les 22 PDF versionnés et à réserver les imports aux essais M10.

Conserver la révision du code, les empreintes du corpus, les versions exactes des modèles, les paramètres, les rôles et les critères de verdict. Garder le 9/9 historique. Tout contrôle ajouté doit être appliqué aux deux révisions. Ne pas écraser les résultats bruts précédents. Partager uniquement une synthèse expurgée par cas.

**Répartition proposée.** Le binôme chargé de l’évaluation termine M09 et la preuve de redémarrage M10, puis consigne les effectifs valides par indicateur. Le responsable de l’application travaille sur les trois protections et leurs tests de régression. Les deux membres vérifient ensemble la comparabilité des mesures avant de publier les écarts selon le [plan de sécurité](../../redteam/PLAN_SECURITE_ET_PASSATION.md).
