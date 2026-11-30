# Prédire l’attrition des clients télécoms

Un fichier CSV représente un lot de clients. Chaque client reçoit un score de risque de résiliation. Le seuil de classification initial est 0,50.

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

La mesure locale sur 100 lignes figure dans `model/metrics.json`. La durée Azure reste à mesurer.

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

## Intégration Azure aujourd’hui

1. **Responsable Azure** — Choisir une région autorisée par l’abonnement d’intégration qui prend en charge Flex Consumption et Container Apps, puis vérifier Cosmos DB. Utiliser les commandes de référence de la section 6 de l’énoncé pour créer le groupe, le budget avec alertes, le stockage, Cosmos DB Free Tier et le couple Log Analytics/Application Insights avec plafond de 0,2 Go par jour. Créer les conteneurs `input`, `output`, `rejected`, `models`, la file `inference-requests`, la base `pipeline` et le conteneur `inferences` avec clé `/fileName`.
2. **Responsable API** — Pousser sur GitHub et relever le SHA publié par la CI sur GHCR. Autoriser Container Apps à lire le package. Déployer l’image dans Container Apps sur le port 8000, avec 0 à 2 réplicas et des sondes sur `/health`. Vérifier les routes `/health`, `/version` et `/predict`.
3. **Responsable Functions** — Créer une Function App Flex Python 3.12 et activer son identité attribuée par le système. Lui donner les rôles de données Storage et Cosmos indiqués dans l’énoncé. Configurer les paramètres `BLOB_URL`, `QUEUE_URL`, `COSMOS_URL`, `API_URL`, et `QueueConnection__queueServiceUri` (même URL que `QUEUE_URL`). Conserver les paramètres d’hébergement Functions. Publier le dossier `functions/` depuis Azure Functions Core Tools ou VS Code. Créer le filtre Event Grid sur `Microsoft.Storage.BlobCreated` et `/blobServices/default/containers/input/` après publication.
4. **Responsable tableau et preuves** — Régler `web/config.js` sur l’URL HTTPS de `/api/recent`, publier le dossier `web/` dans `$web` et autoriser uniquement l’origine du site dans le CORS Functions. Utiliser les fichiers de démonstration, avec des identifiants fictifs. Déposer `examples/valid.csv`, puis `examples/invalid.csv`. Vérifier le résultat dans `output/`, le motif dans `rejected/` et le tableau de bord après son prochain rafraîchissement.

Le workflow `.github/workflows/deploy.yml` démarre après une CI réussie sur `main` et attend l’approbation de l’environnement GitHub `production`. Le propriétaire du dépôt doit configurer cet environnement avec un relecteur obligatoire et les variables non sensibles `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, `RESOURCE_GROUP`, `CONTAINER_APP`, `CONTAINER_ENV`, `APP_INSIGHTS`, `FUNCTION_APP`, `STORAGE_ACCOUNT` et `COSMOS_ACCOUNT`. Le sujet OIDC doit correspondre exactement à `repo:MimaaS15/projet-telecom:environment:production`. L’identité GitHub reçoit le rôle Contributor sur le seul groupe du projet ; les rôles de données de la Function App et les droits de publication Blob de l’identité GitHub sont attribués séparément par le propriétaire de l’abonnement. Aucun mot de passe ni clé Azure ne doit être placé dans GitHub.

Le workflow publie l’image vérifiée, contrôle le SHA avec `/version`, publie les trois fonctions, relie Event Grid après la publication du dispatcher, puis met en ligne le modèle et le site statique. Il suppose que le socle Azure et ses rôles existent déjà. Le premier déploiement ne doit être approuvé qu’après cette préparation.

## Points à finaliser et preuves à joindre

- Azure réel : région, CI GitHub, OIDC, tests des déclencheurs et du tableau de bord, vérification de la descente à zéro réplica.
- Rejets : le dispatcher conserve l’original et un motif JSON ; vérifier les deux blobs dans Azure.
- Observabilité : l’API initialise Azure Monitor OpenTelemetry lorsque la chaîne Application Insights est fournie et émet deux métriques personnalisées. Vérifier leur arrivée dans Azure et démontrer l’alerte. Le worker journalise le nombre de clients et la latence du modèle.
- File poison : provoquer un échec contrôlé en intégration, par exemple pointer temporairement `API_URL` vers le chemin d’un service de test qui répond en erreur, puis laisser cinq tentatives aboutir et restaurer l’URL.
- Captures KQL, résultats Azure, coûts, preuve de suppression, vidéo de cinq minutes maximum et soutenance. Suivre la liste des sections 4 et 9 de l’énoncé.
