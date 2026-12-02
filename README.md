# Prédire l’attrition des clients télécoms

Un fichier CSV représente un lot de clients. Chaque client reçoit un score de risque de résiliation. Le seuil de classification initial est 0,50.

**Démonstration Azure :** [tableau de bord](https://sttelecomft26.z1.web.core.windows.net/) · [santé de l’API](https://api-telecom-ft26.icydesert-89a8fe27.switzerlandnorth.azurecontainerapps.io/health). Le [déploiement automatique](https://github.com/MimaaS15/projet-telecom/actions/runs/46525094257) a réussi sur mon abonnement étudiant après validation de l’environnement GitHub `production`.

Pour la présentation, j’ai déposé un [lot de 300 clients](examples/presentation-300.csv) provenant uniquement du jeu de test. Le modèle en a classé **70 à risque**. Après les deux tests de 3 clients, le tableau de bord affiche **306 clients, dont 72 à risque**, répartis en trois lots valides. La méthode de sélection du grand lot est dans [docs/presentation-300.md](docs/presentation-300.md).

```mermaid
flowchart TD
    I[Blob input] --> E[Event Grid]
    E --> D[Dispatcher]
    D -->|Valide| Q[Storage Queue]
    D -->|Invalide| R[Blob rejected]
    Q --> W[Worker]
    W --> A[FastAPI sur Container Apps]
    W --> O[Blob output]
    W --> C[Cosmos DB]
    C --> H[Function recent]
    H --> T[Tableau de bord statique]
    Q -->|Cinq échecs| P[File poison]
```

## Modèle et vérification locale

Le [CSV Telco Customer Churn d’IBM](https://github.com/IBM/telco-customer-churn-on-icp4d/blob/master/data/Telco-Customer-Churn.csv) contient 7 043 observations. Le CSV source se télécharge séparément. Vérifier et citer les conditions d’utilisation du jeu de données avant le rendu. Le modèle versionné exclut `customerID` et `Churn` des variables d’entrée. Il utilise une régression logistique et un jeu de test stratifié de 20 %, avec une graine de 42.

| Sur le jeu de test | ROC-AUC | F1 |
|---|---:|---:|
| Régression logistique | 0,842 | 0,604 |
| Classe majoritaire | 0,500 | 0,000 |

La mesure locale sur 100 lignes figure dans `model/metrics.json`. Le test Azure du 30 novembre 2026 a traité trois clients : un client à risque et deux sous le seuil. L’API a indiqué 18 ms pour son calcul ; cette valeur ne comprend pas le temps du circuit complet entre le dépôt du CSV et l’affichage.

Dans le dossier du projet, avec Python 3.12 et un environnement virtuel activé :

```bash
python -m pip install -r api/requirements.txt pytest httpx
python -m pytest -q
python -m uvicorn api.app:app --port 8000
```

Dans un second terminal :

```bash
curl -fsS http://localhost:8000/health
python -c 'import csv,json; print(json.dumps({"clients":list(csv.DictReader(open("examples/valid.csv")))}))' |
  curl -fsS http://localhost:8000/predict -H 'Content-Type: application/json' --data-binary @-
```

Pour réentraîner : installer `model/requirements.txt`, télécharger le CSV IBM et exécuter `python model/train.py CHEMIN_DU_CSV`. Pour construire l’image : `docker build -f api/Dockerfile -t telecom-api .`

## Intégration Azure

1. **Responsable Azure** — Choisir une région autorisée par l’abonnement d’intégration qui prend en charge Flex Consumption et Container Apps, puis vérifier Cosmos DB. Utiliser les commandes de référence de la section 6 de l’énoncé pour créer le groupe, le budget avec alertes, le stockage, Cosmos DB Free Tier et le couple Log Analytics/Application Insights avec plafond de 0,2 Go par jour. Créer les conteneurs `input`, `output`, `rejected`, `models`, la file `inference-requests`, la base `pipeline` et le conteneur `inferences` avec clé `/fileName`.
2. **Responsable API** — Pousser sur GitHub et relever le SHA publié par la CI sur GHCR. Autoriser Container Apps à lire le package. Déployer l’image dans Container Apps sur le port 8000, avec 0 à 2 réplicas et des sondes sur `/health`. Vérifier les routes `/health`, `/version` et `/predict`.
3. **Responsable Functions** — Créer une Function App Flex Python 3.12 et activer son identité attribuée par le système. Lui donner les rôles de données Storage et Cosmos indiqués dans l’énoncé. Configurer les paramètres `BLOB_URL`, `QUEUE_URL`, `COSMOS_URL`, `API_URL`, et `QueueConnection__queueServiceUri` (même URL que `QUEUE_URL`). Conserver les paramètres d’hébergement Functions. Publier le dossier `functions/` depuis Azure Functions Core Tools ou VS Code. Créer le filtre Event Grid sur `Microsoft.Storage.BlobCreated` et `/blobServices/default/containers/input/` après publication.
4. **Responsable tableau et preuves** — Régler `web/config.js` sur l’URL HTTPS de `/api/recent`, publier le dossier `web/` dans `$web` et autoriser uniquement l’origine du site dans le CORS Functions. Utiliser les fichiers de démonstration, avec des identifiants fictifs. Déposer `examples/valid.csv`, puis `examples/invalid.csv`. Vérifier le résultat dans `output/`, le motif dans `rejected/` et le tableau de bord après son prochain rafraîchissement.

Le workflow `.github/workflows/deploy.yml` démarre après une CI réussie sur `main` et attend mon approbation dans l’environnement GitHub `production`. Cet environnement est limité à `main` et contient les variables non sensibles `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, `RESOURCE_GROUP`, `CONTAINER_APP`, `CONTAINER_ENV`, `APP_INSIGHTS`, `FUNCTION_APP`, `STORAGE_ACCOUNT` et `COSMOS_ACCOUNT`. Le sujet OIDC observé dans le jeton GitHub et enregistré dans Azure est exactement `repo:MimaaS15@360226842/projet-telecom@1476785081:environment:production`. L’identité GitHub reçoit le rôle Contributor sur le seul groupe du projet ; les rôles de données de la Function App et les droits de publication Blob de l’identité GitHub sont attribués séparément. Aucun mot de passe ni clé Azure n’est placé dans GitHub.

Le workflow publie l’image vérifiée, contrôle le SHA avec `/version`, publie les trois fonctions, relie Event Grid après la publication du dispatcher, puis met en ligne le modèle et le site statique. Il suppose que le socle Azure et ses rôles existent déjà. J’ai vérifié en production le commit `810a51b0d5bc61d7c2ba294684b41ff7b565e603`.

## Requêtes de suivi dans Log Analytics

J’ai exécuté ces trois requêtes dans l’espace `log-telecom-ft26`. Le 30 novembre 2026, elles ont montré deux lots et 303 clients traités, puis les latences de 22,2 ms et 18,5 ms pour les deux fichiers. Les requêtes HTTP de `recent` renvoyaient principalement le code 200. Les captures du portail restent à joindre au rendu.

**Inférences par heure**

```kusto
AppTraces
| where Message has "telecom.persisted"
| extend d = parse_json(Message)
| summarize lots = count(), clients = sum(toint(d.clients)) by bin(TimeGenerated, 1h)
| order by TimeGenerated desc
```

**Cinq fichiers les plus lents**

```kusto
AppTraces
| where Message has "telecom.persisted"
| extend d = parse_json(Message)
| project fichier = tostring(d.fileName), clients = toint(d.clients),
          latence_ms = todouble(d.latencyMs)
| top 5 by latence_ms desc
```

**Codes HTTP et erreurs**

```kusto
AppRequests
| summarize requetes = count() by Name, ResultCode
| order by requetes desc
```

### État du déploiement Azure

J’ai créé les ressources dans `rg-telecom-ft26` en Suisse du Nord, sur mon abonnement Azure for Students. Le budget mensuel de 20 € possède des alertes à 20 %, 50 % et 80 %. La base Cosmos DB utilise le niveau gratuit. L’API utilise l’image publique GHCR du commit déployé. J’ai supprimé le registre Azure Container Registry Basic qui servait aux premiers essais.

Le 30 novembre 2026, j’ai vérifié les routes `/health`, `/version` et `/predict` de l’API, les trois fonctions `dispatcher`, `worker` et `recent`, ainsi que l’abonnement Event Grid. Le CSV valide a produit un fichier dans `output/` et une ligne dans Cosmos DB. Le CSV invalide a été conservé dans `rejected/` avec le motif `Colonnes CSV incorrectes`. Le tableau de bord affiche le lot valide et le graphique correspondant. Les noms des fichiers de test et les résultats figurent dans [docs/deploiement-azure.md](docs/deploiement-azure.md).

La [demande de fusion #1](https://github.com/MimaaS15/projet-telecom/pull/1) a été intégrée à `main`. Le [déploiement GitHub Actions](https://github.com/MimaaS15/projet-telecom/actions/runs/46525094257) a réussi après correction du sujet OIDC. Un nouveau CSV valide a produit trois prédictions, dont une à risque ; un CSV invalide a été rejeté avec le motif `Colonnes CSV incorrectes`. Le tableau de bord affiche le nouveau lot.

## Points à finaliser et preuves à joindre

- GitHub Actions : l’authentification OIDC et le déploiement automatique sont vérifiés. La descente à zéro réplica a également été vérifiée.
- Rejets : le dispatcher conserve l’original et un motif JSON ; une démonstration Azure est vérifiée.
- Observabilité : les métriques personnalisées `telecom.inferences` et `telecom.model.duration` sont présentes dans Azure. L’alerte de taux d’erreur surveille désormais les échecs du `worker` ; son déclenchement reste à confirmer. Le worker journalise le nombre de clients et la latence du modèle.
- File poison : un message non JSON a été placé dans `inference-requests` ; après cinq essais, il est apparu dans `inference-requests-poison`. Les autres fichiers n’ont pas été affectés.
- Captures KQL, résultats Azure, coûts et preuve de suppression après la démonstration. La consigne actualisée remplace la soutenance en direct par une [vidéo de 10 minutes maximum](docs/video.md) : résultats et interprétation, puis conclusion et perspectives. Le dépôt avec les autres livrables est annoncé pour le vendredi 4 décembre au soir ; je dois encore vérifier l’heure exacte sur Bootscamp.
