# Résultats de surveillance Azure

J’ai relancé les trois requêtes KQL indiquées dans le README sur l’espace `log-telecom-ft26`, le 2 décembre 2026. Elles portent sur les données des trente derniers jours.

| Requête | Résultat observé |
|---|---|
| Inférences par jour | Le 30 novembre : 3 lots et 306 clients traités. |
| Fichiers les plus lents | `deploiement-main-valid-810a51b.csv` : 25,58 ms ; `presentation-300-20261130.csv` : 22,19 ms ; `demo-valid-20261130121020.csv` : 18,45 ms. Ces durées sont celles du modèle, pas du circuit complet. |
| Codes et erreurs | À l’heure de la capture, `recent` : 409 réponses 200 et 1 réponse 499 ; `worker` : 13 appels avec code interne 0 ; `dispatcher` : 5 appels avec code interne 0. Le code interne 0 ne suffit pas à lui seul pour conclure à un succès : il faut aussi regarder le champ `Success`. |

Le 2 décembre, j’ai envoyé un seul message non JSON dans `inference-requests` pour vérifier l’alerte sur les échecs du worker. La requête `AppRequests` a ensuite montré cinq échecs sur cinq traitements dans la tranche de cinq minutes du test. La règle `erreurs-telecom-ft26` est activée, avec une évaluation toutes les quinze minutes et un seuil de 10 %. Azure a ensuite créé l’alerte **Telecom - erreurs de prediction**, de sévérité 3, en état `Fired` le 2 décembre à 07:57:52 UTC (08:57:52 à Paris).
