# NexaCommerce Data Analysis – Projet 1

## 📋 Description

Analyse exploratoire et audit de qualité des données opérationnelles de **NexaCommerce Cameroun**, startup spécialisée dans le commerce digital et la livraison de proximité (Douala, Yaoundé, Bafoussam).

Ce projet couvre 4 semaines :
1. **Semaine 1** : Engineering Python – chargement, inspection et documentation des datasets
2. **Semaine 2** : Audit SQL – qualité des données, KPIs, optimisation
3. **Semaine 3** : Analyse statistique – distributions, tests d'hypothèses, corrélations
4. **Semaine 4** : EDA complète – pipeline de nettoyage, visualisations, rapport final

## 🏗️ Structure du projet

```
nexacommerce_project/
├── src/nexacommerce/        # Modules Python
│   ├── __init__.py
│   ├── config.py            # Configuration centralisée
│   ├── data_loader.py       # Chargement des données (classes + générateurs)
│   ├── data_cleaner.py      # Pipeline de nettoyage
│   └── data_inspector.py    # Inspection et audit qualité
├── tests/                   # Tests unitaires Pytest
│   ├── test_data_loader.py
│   ├── test_data_inspector.py
│   └── test_data_cleaner.py
├── notebooks/               # Notebooks Jupyter
│   ├── S3_analyse_statistique.ipynb
│   └── S4_eda_rapport_final.ipynb
├── sql/                     # Scripts SQL
│   ├── schema_nexa.sql
│   └── S2_audit_analyse.sql
├── data/                    # Données brutes (non versionnées)
├── outputs/                 # Graphiques et exports
├── pyproject.toml           # Configuration Poetry
├── .pre-commit-config.yaml  # Hooks pre-commit
└── README.md
```

## 🚀 Installation

```bash
# Cloner le dépôt
git clone <url-du-depot>
cd nexacommerce_project

# Installer les dépendances avec Poetry
poetry install

# Activer les hooks pre-commit
poetry run pre-commit install
```

## 🧪 Lancer les tests

```bash
poetry run pytest
# Avec rapport de couverture
poetry run pytest --cov=src/nexacommerce --cov-report=html
```

## 📊 Données

Les datasets (non versionnés) doivent être placés dans `data/` :
- `orders.csv` – 12 500 commandes (2022-2025)
- `customers.csv` – 2 380 clients
- `order_items.csv` – ~31 000 lignes détail
- `couriers.csv` – 47 livreurs

## 👤 Auteur

**Mahop Olivier Constantin (Olivic)** – Junior Data Engineer  
DHI Academy – Formation Data & AI Engineering  
Mars 2026
