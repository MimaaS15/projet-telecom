# Démonstration Azure du 30 novembre 2026

J’ai déployé le circuit sur mon abonnement Azure for Students, dans le groupe `rg-telecom-ft26` en Suisse du Nord.

| Élément | Résultat vérifié |
|---|---|
| [Tableau de bord](https://sttelecomft26.z1.web.core.windows.net/) | Le graphique affiche 1 client à risque et 2 sous le seuil. |
| [API](https://api-telecom-ft26.icydesert-89a8fe27.switzerlandnorth.azurecontainerapps.io/health) | `/health` répond 200 ; `/version` indique le commit `6ddd89f165499ca51ac954dc972d96870f72703c`. |
| Functions | `dispatcher`, `worker` et `recent` sont indexées ; `/api/recent` répond 200. |
| Event Grid | L’abonnement `blob-to-dispatcher` est actif sur les créations de fichiers dans `input/`. |
| Fichier valide | `demo-valid-20261130121020.csv` : 3 prédictions, dont 1 client à risque ; le résultat est dans `output/` et Cosmos DB. |
| Fichier invalide | `demo-invalid-20261130121020.csv` : original et `motif.json` dans `rejected/`, avec « Colonnes CSV incorrectes ». |
| Lot de présentation | `presentation-300-20261130.csv` : 300 clients, dont 70 prédits à risque ; résultat dans `output/` et Cosmos DB. |
| Retour à zéro | La révision active `api-telecom-ft26--latest` affichait `replicas: 0` et `runningState: ScaledToZero` après une période sans trafic. |
| File poison | Un unique message de test non JSON a échoué cinq fois. La file normale est revenue à 0 message et `inference-requests-poison` contient 1 message. |
| CI | Les vérifications de la branche ont réussi sur GitHub. |

Le tableau et l’API sont publics pour la démonstration. Le package GHCR de l’API est désormais accessible sans authentification ; je l’ai vérifié sur le manifeste de l’image. Le registre Azure Container Registry Basic est encore actif et entraîne un coût tant que je le garde. Le budget de 20 € envoie des alertes, mais ne coupe pas automatiquement les ressources. L’environnement GitHub `production` reste à régler par le propriétaire du dépôt avant le premier déploiement automatique.

Pour le test de la file poison, j’ai envoyé le texte non JSON `not-json` directement dans `inference-requests`. Le `worker` ne pouvait pas le décoder. Le réglage `maxDequeueCount: 5` de `functions/host.json` a déplacé le message dans `inference-requests-poison`. Ce test n’a modifié aucun résultat client.

Les deux métriques personnalisées `telecom.inferences` et `telecom.model.duration` sont présentes dans Application Insights. L’alerte `erreurs-telecom-ft26` surveille maintenant le taux d’échec du `worker` dans `AppRequests`, car les appels HTTP de l’API n’apparaissaient pas dans cette table. Les cinq échecs contrôlés du test de la file poison donnent un taux de 100 % dans la requête ; le déclenchement effectif de l’alerte est encore à confirmer.
