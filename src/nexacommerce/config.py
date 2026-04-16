"""
Configuration centralisée du projet NexaCommerce.

Toutes les constantes, chemins et paramètres sont définis ici
pour éviter le hardcoding dans les modules.
"""

import os
from pathlib import Path

# ── Chemins ──────────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
SQL_DIR = PROJECT_ROOT / "sql"
OUTPUT_DIR = PROJECT_ROOT / "outputs"

# Fichiers de données
ORDERS_FILE = DATA_DIR / "orders.csv"
CUSTOMERS_FILE = DATA_DIR / "customers.csv"
ORDER_ITEMS_FILE = DATA_DIR / "order_items.csv"
COURIERS_FILE = DATA_DIR / "couriers.csv"

# ── Mapping des fichiers par nom logique ─────────────────────
DATASET_FILES = {
    "orders": ORDERS_FILE,
    "customers": CUSTOMERS_FILE,
    "order_items": ORDER_ITEMS_FILE,
    "couriers": COURIERS_FILE,
}

# ── Constantes métier ────────────────────────────────────────
CITIES = ["douala", "yaounde", "bafoussam"]

STATUS_MAPPING = {
    "livré": "delivered",
    "livre": "delivered",
    "livré ": "delivered",
    "en_retard": "late",
    "en retard": "late",
    "retard": "late",
    "annulé": "cancelled",
    "annule": "cancelled",
    "en_cours": "in_progress",
    "en cours": "in_progress",
}

CATEGORY_MAPPING = {
    "epicerie": "Épicerie",
    "épicérie": "Épicerie",
    "épicerie": "Épicerie",
    "pharmacie": "Pharmacie",
    "restauration": "Restauration",
    "boissons": "Boissons",
    "produits frais": "Produits frais",
    "électronique": "Électronique",
    "electronique": "Électronique",
    "cosmétiques": "Cosmétiques",
    "cosmetiques": "Cosmétiques",
    "hygiène": "Hygiène",
    "hygiene": "Hygiène",
    "vêtements": "Vêtements",
    "vetements": "Vêtements",
    "papeterie": "Papeterie",
}

# ── Seuils d'analyse ─────────────────────────────────────────
LOYALTY_SCORE_MIN = 0.0
LOYALTY_SCORE_MAX = 100.0
DELIVERY_TIME_MAX_MINUTES = 300  # seuil raisonnable
ALPHA_SIGNIFICANCE = 0.05  # seuil tests statistiques

# ── Encodage ─────────────────────────────────────────────────
CSV_ENCODING = os.environ.get("NEXA_CSV_ENCODING", "utf-8")
CSV_SEPARATOR = os.environ.get("NEXA_CSV_SEP", ",")
