# Tawssil Meknès — Villes desservies & Délai de livraison

Copie autonome de l'outil de vérification des villes desservies et d'estimation de délai de livraison Tawssil, générée à partir du plan SLA CSV.

## Fichiers

- `index.html` : application web autonome (HTML/CSS/JS + logo intégré, aucune dépendance externe).
- `plan_sla_tawssil.csv` : plan de livraison source (`DELIVERY SLA TAWSSIL – Plan applicable au 01/12/2026`).
- `build_plan.py` : script Python qui lit le CSV et régénère `const PLAN = ...;` dans `index.html`.

## Mettre à jour le plan depuis un nouveau CSV

```bash
python build_plan.py
```

Par défaut, `build_plan.py` lit `plan_sla_tawssil.csv` et met à jour `index.html`. Des chemins personnalisés peuvent être passés avec `--csv` et `--html`.

## Utilisation

Ouvrir `index.html` directement dans un navigateur ou le déployer sur n'importe quel hébergement statique.
