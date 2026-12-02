# Vidéo de présentation — 10 minutes maximum

La vidéo enregistrée remplace la soutenance en direct. Je peux montrer le projet dans Azure et sur le tableau de bord, ou commenter des slides si les ressources Azure ne sont plus disponibles. L’heure précise du dépôt, annoncé pour le vendredi 4 décembre au soir, reste à vérifier sur Bootscamp.

| Temps indicatif | Ce que je montre | Ce que j’explique |
|---|---|---|
| 0:00–0:45 | Titre et objectif | Je prédis le risque de résiliation de clients télécoms à partir d’un fichier CSV. |
| 0:45–2:00 | Schéma du README | Le fichier arrive dans Blob Storage ; Event Grid déclenche le dispatcher ; une file transmet le travail au worker ; l’API prédit ; Cosmos DB et le tableau affichent les résultats. |
| 2:00–3:00 | Dépôt GitHub et exécution GitHub Actions réussie | La CI vérifie le code et l’image. Le déploiement en production attend une approbation, puis publie l’API, les Functions et le site. |
| 3:00–5:00 | Un CSV valide puis le tableau de bord | Les 3 lots affichés représentent 306 clients, dont 72 au-dessus du seuil de risque de 50 %. Le grand lot de 300 clients contient 70 clients à risque. Ce score aide à prioriser une analyse commerciale ; il ne prouve pas qu’un client va partir. |
| 5:00–6:00 | Rejet d’un CSV invalide | Une erreur de colonnes mène au dossier `rejected/` avec un motif JSON. Le fichier ne produit pas de prédictions trompeuses. |
| 6:00–7:15 | Application Insights et trois requêtes KQL | Je montre le nombre de lots et de clients traités, les latences et les codes de réponse. Je distingue la latence du modèle du temps de bout en bout. |
| 7:15–8:15 | Coûts et sécurité | Je montre le budget, le coût réel et le registre temporaire supprimé. Les identités managées et l’approbation GitHub évitent de stocker des secrets dans le dépôt. |
| 8:15–9:30 | Conclusion et perspectives | J’ai appris à relier des services asynchrones, à tester les rejets et à surveiller le coût. J’améliorerais la qualité des données, la calibration du seuil de 50 %, les tests de charge et la gestion des alertes. |

Je garde une marge de 30 secondes pour éviter de dépasser 10 minutes. Si une démonstration Azure est lente, je passe aux captures déjà préparées. Je termine en montrant le lien du tableau de bord et celui du dépôt.
