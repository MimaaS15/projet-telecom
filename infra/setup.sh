#!/usr/bin/env bash
# Socle Azure du projet télécom. Exécuter depuis le dépôt après connexion Azure.
# Le budget doit être créé et vérifié avant de lancer ce script.
set -euo pipefail

RG=rg-telecom-ft26
LOC=switzerlandnorth
ST=sttelecomft26
COSMOS=cosmos-telecom-ft26
LAW=log-telecom-ft26
AI=appi-telecom-ft26
ENV=cae-telecom-ft26
FUNC=func-telecom-ft26
ID=id-github-telecom-ft26

# Groupe et stockage pour les entrées, sorties, rejets, modèles et messages.
az group create -n "$RG" -l "$LOC" --tags projet=dscc equipe=telecom -o none
az storage account create -n "$ST" -g "$RG" -l "$LOC" \
  --sku Standard_LRS --kind StorageV2 --min-tls-version TLS1_2 \
  --allow-blob-public-access false -o none
for container in input output rejected models; do
  az storage container create --account-name "$ST" -n "$container" -o none
done
az storage queue create --account-name "$ST" -n inference-requests -o none
az storage blob service-properties update --account-name "$ST" \
  --static-website --index-document index.html -o none

# Supervision plafonnée à 0,2 Go de journaux par jour.
az monitor log-analytics workspace create -g "$RG" -n "$LAW" -l "$LOC" \
  --quota 0.2 -o none
law_id=$(az monitor log-analytics workspace show -g "$RG" -n "$LAW" --query id -o tsv)
az monitor app-insights component create --app "$AI" -g "$RG" -l "$LOC" \
  --workspace "$law_id" -o none
workspace_id=$(az monitor log-analytics workspace show -g "$RG" -n "$LAW" \
  --query customerId -o tsv)
workspace_key=$(az monitor log-analytics workspace get-shared-keys -g "$RG" \
  -n "$LAW" --query primarySharedKey -o tsv)
az containerapp env create -n "$ENV" -g "$RG" -l "$LOC" \
  --logs-workspace-id "$workspace_id" --logs-workspace-key "$workspace_key" -o none
unset workspace_key

# Cosmos Free Tier : un seul compte gratuit par abonnement. Vérifier qu'aucun
# autre compte Free Tier n'existe avant de lancer cette étape.
az cosmosdb create -n "$COSMOS" -g "$RG" --enable-free-tier true \
  --locations regionName="$LOC" failoverPriority=0 isZoneRedundant=False -o none
az cosmosdb sql database create -a "$COSMOS" -g "$RG" -n pipeline \
  --throughput 400 -o none
az cosmosdb sql container create -a "$COSMOS" -g "$RG" -d pipeline \
  -n inferences --partition-key-path /fileName -o none

# Fonctions à la demande, sans instance réservée.
az functionapp create -n "$FUNC" -g "$RG" --storage-account "$ST" \
  --app-insights "$AI" --flexconsumption-location "$LOC" \
  --runtime python --runtime-version 3.12 --instance-memory 512 -o none
az functionapp identity assign -n "$FUNC" -g "$RG" -o none

# L'identité de GitHub est créée sans secret. Sa fédération et ses droits restent
# limités à l'environnement production et au groupe rg-telecom-ft26.
az identity create -n "$ID" -g "$RG" -l "$LOC" -o none

# Les rôles de données sont distincts du rôle Contributor sur Azure Resource Manager.
function_pid=$(az functionapp identity show -n "$FUNC" -g "$RG" --query principalId -o tsv)
storage_id=$(az storage account show -n "$ST" -g "$RG" --query id -o tsv)
cosmos_id=$(az cosmosdb show -n "$COSMOS" -g "$RG" --query id -o tsv)
for role in 'Storage Blob Data Owner' 'Storage Queue Data Contributor'; do
  az role assignment create --role "$role" --assignee-object-id "$function_pid" \
    --assignee-principal-type ServicePrincipal --scope "$storage_id" -o none
done
az cosmosdb sql role assignment create -a "$COSMOS" -g "$RG" --scope / \
  --principal-id "$function_pid" \
  --role-definition-id 00000000-0000-0000-0000-000000000002 -o none

# Le jeton GitHub n'est accepté que pour ce dépôt et cet environnement.
az identity federated-credential create -g "$RG" --identity-name "$ID" \
  --name github-production --issuer https://token.actions.githubusercontent.com \
  --subject 'repo:MimaaS15/projet-telecom:environment:production' \
  --audiences api://AzureADTokenExchange -o none
github_pid=$(az identity show -g "$RG" -n "$ID" --query principalId -o tsv)
group_id=$(az group show -n "$RG" --query id -o tsv)
az role assignment create --role Contributor --assignee-object-id "$github_pid" \
  --assignee-principal-type ServicePrincipal --scope "$group_id" -o none
az role assignment create --role 'Storage Blob Data Contributor' \
  --assignee-object-id "$github_pid" \
  --assignee-principal-type ServicePrincipal --scope "$storage_id" -o none

# Une image publiée par la CI est nécessaire avant la création de l'API.
# Exemple : IMAGE=ghcr.io/mimaas15/projet-telecom/api:1.0.0 bash infra/setup.sh
if [[ -n "${IMAGE:-}" ]]; then
  az containerapp create -n api-telecom-ft26 -g "$RG" --environment "$ENV" \
    --image "$IMAGE" --target-port 8000 --ingress external \
    --cpu 0.25 --memory 0.5Gi --min-replicas 0 --max-replicas 2 -o none
  api_fqdn=$(az containerapp show -g "$RG" -n api-telecom-ft26 \
    --query properties.configuration.ingress.fqdn -o tsv)
  az functionapp config appsettings set -g "$RG" -n "$FUNC" --settings \
    BLOB_URL="https://$ST.blob.core.windows.net" \
    QUEUE_URL="https://$ST.queue.core.windows.net" \
    QueueConnection__queueServiceUri="https://$ST.queue.core.windows.net" \
    QueueConnection__credential=managedidentity \
    COSMOS_URL="https://$COSMOS.documents.azure.com:443/" \
    API_URL="https://$api_fqdn" -o none
fi
