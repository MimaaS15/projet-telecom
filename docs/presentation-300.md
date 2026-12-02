# Démonstration sur 300 clients

J’ai pris 300 lignes dans les 20 % de données mises de côté lors de l’entraînement du modèle. La séparation utilise la graine 42 ; l’échantillon utilise la graine 24. Les identifiants d’origine ont été remplacés par `PRES-0001` à `PRES-0300`. La colonne `Churn`, qui donne la réponse réelle, n’a pas été envoyée à l’API.

Source : [jeu IBM Telco Customer Churn](https://github.com/IBM/telco-customer-churn-on-icp4d/blob/master/data/Telco-Customer-Churn.csv), 7 043 lignes. Le dépôt IBM publie une [licence Apache 2.0](https://github.com/IBM/telco-customer-churn-on-icp4d/blob/master/LICENSE) pour son code pattern ; il ne précise pas de licence distincte pour le CSV.

## Résultat du passage sur Azure

| Mesure | Résultat |
|---|---:|
| Clients analysés dans ce lot | 300 |
| Clients prédits à risque (seuil 50 %) | 70 |
| Clients réellement partis dans cet échantillon | 80 |
| ROC-AUC sur ces 300 clients | 0,867 |
| F1 sur ces 300 clients | 0,693 |
| Précision | 0,743 |
| Rappel | 0,650 |
| Temps de calcul renvoyé par l’API | 22,2 ms |

La matrice de confusion est : 202 vrais négatifs, 18 faux positifs, 28 faux négatifs et 52 vrais positifs. Les métriques de référence du modèle, calculées sur **tout** le jeu de test, restent celles du [README](../README.md) et de [model/metrics.json](../model/metrics.json).

Le [tableau de bord Azure](https://sttelecomft26.z1.web.core.windows.net/) affiche 306 clients et 72 à risque, car il contient aussi deux lots de test de trois clients chacun. La ligne `presentation-300-20261130.csv` montre le résultat propre à ce lot : 300 clients et 70 à risque.
