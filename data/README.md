# NexaCommerce Cameroun – Jeux de Données
## Projet 1 – Mois 1 : Fondations Data Engineering

---

## Contenu du Dossier

| Fichier | Lignes | Taille | Description |
|---|---|---|---|
| `orders.csv` | 12 500 | ~1.1 MB | Commandes (2022–2025) avec impuretés |
| `customers.csv` | 2 380 | ~164 KB | Clients avec doublons et formats incohérents |
| `order_items.csv` | ~31 000 | ~1.9 MB | Détail produits par commande |
| `couriers.csv` | 47 | ~3 KB | Livreurs partenaires |
| `schema_nexa.sql` | — | ~8 KB | Schéma MySQL + notes techniques |

---

## Impuretés Volontaires (à corriger dans le cadre du projet)

Ces jeux de données reproduisent fidèlement la réalité terrain.
Ne cherchez pas à les "réparer" avant d'avoir fait votre audit.

### orders.csv
- **order_date** : 6 formats différents (DD/MM/YYYY, YYYY-MM-DD, MM/DD/YYYY, etc.)
- **status** : ~15 variantes orthographiques (livré, Livré, LIVRE, en_retard, retard…)
- **city** : casse variable (Douala, douala, DOUALA, "Douala ")
- **product_category** : ~15% NULL, orthographe variable (Épicerie, epicerie, Épicérie…)
- **total_amount_xaf** : ~2% valeurs négatives, ~3% NULL
- **delivery_time_min** : ~12% NULL (commandes non terminées ou données perdues)
- **~3% de commandes orphelines** (customer_id sans correspondance dans customers)

### customers.csv
- **~280 doublons** : même personne avec customer_id différent
- **phone** : 6 formats différents (+2376XXXXXXXX, 6XXXXXXXX, 237-6XX…)
- **city** : casse variable
- **loyalty_score** : ~4% valeurs > 100 (outliers), ~6% NULL
- **name** : casse et ordre prénom/nom variables

---

## Chargement Rapide (Python)

```python
import pandas as pd

orders = pd.read_csv('orders.csv', low_memory=False)
customers = pd.read_csv('customers.csv', low_memory=False)
items = pd.read_csv('order_items.csv')
couriers = pd.read_csv('couriers.csv')

print(f"Commandes : {len(orders):,} lignes")
print(f"Clients   : {len(customers):,} lignes")
print(f"Items     : {len(items):,} lignes")
print(f"Livreurs  : {len(couriers):,} lignes")
```

---

## Schéma Relationnel

```
customers (customer_id PK)
    └── orders (order_id PK, customer_id FK*)
            └── order_items (item_id PK, order_id FK)
                    └── products (product_id PK)

couriers (courier_id PK)
    └── orders (courier_id FK)

* FK non enforced en base — des orphelins existent
```

---

## Période Couverte
- Premières commandes : Janvier 2022
- Dernières commandes : Mars 2025
- Croissance : ~50 commandes/jour en 2022 → ~2 800 commandes/jour en 2025

---

*Données synthétiques générées pour usage pédagogique – DHI Executive Training*
