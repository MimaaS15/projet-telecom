# Preuves visuelles du 2 décembre 2026

J’ai exporté les pages réellement affichées dans Safari, puis créé une image PNG de chaque page pour les consulter rapidement. Le PDF d’origine est conservé à côté de l’image.

| Preuve | Image |
|---|---|
| Tableau de bord : 3 lots, 306 clients, 72 à risque | [dashboard-telecom.png](dashboard-telecom.png) |
| Azure Storage : trois fichiers de résultats dans `output/` | [azure-sorties.png](azure-sorties.png) |
| Azure Storage : dossiers des deux fichiers rejetés dans `rejected/` | [azure-rejets.png](azure-rejets.png) |
| KQL : volumes par heure, 3 lots et 306 clients au total | [kql-volumes.png](kql-volumes.png) |
| KQL : latence du modèle pour chacun des trois lots | [kql-latences.png](kql-latences.png) |
| KQL : codes des requêtes Azure Functions | [kql-codes-http.png](kql-codes-http.png) |
| Azure Monitor : alerte « Telecom - erreurs de prediction » déclenchée | [alerte-declenchee.png](alerte-declenchee.png) |
| Azure Cost Analysis : filtre `projet=dscc`, coût réel de 0,09 € et budget de 20 €/mois | [couts-projet-dscc-2026-12-02.png](couts-projet-dscc-2026-12-02.png) |

Les compteurs de requêtes HTTP évoluent avec l’usage du tableau de bord. Le code interne `0` des appels `worker` et `dispatcher` ne prouve pas à lui seul que chaque traitement a réussi.
