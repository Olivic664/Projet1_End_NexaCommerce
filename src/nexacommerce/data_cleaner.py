"""
Module de nettoyage et normalisation des données NexaCommerce.

Contient les fonctions de transformation pour :
    - Normalisation des numéros de téléphone camerounais
    - Standardisation des noms de villes
    - Normalisation des statuts de commande
    - Nettoyage des catégories produits
    - Normalisation des dates
    - Détection et traitement des outliers (méthode IQR)
"""

import re
from typing import Optional

import numpy as np
import pandas as pd

from nexacommerce.config import (
    CATEGORY_MAPPING,
    CITIES,
    LOYALTY_SCORE_MAX,
    LOYALTY_SCORE_MIN,
    STATUS_MAPPING,
)


def normalize_phone(phone: Optional[str]) -> Optional[str]:
    """
    Normalise un numéro de téléphone camerounais au format 6XXXXXXXX.

    Gère les formats :
        - 6XXXXXXXX (local)
        - +2376XXXXXXXX
        - 2376XXXXXXXX
        - 237-6XX-XXX-XXX
        - (+237) 6XXXXXXXX
        - 00237 6 XXXX XXXX XX XX XX
        - 6 XX XX XX XX (avec espaces)

    Args:
        phone: Numéro brut (peut être None).

    Returns:
        Numéro normalisé (9 chiffres) ou None si invalide.

    Example:
        >>> normalize_phone("+237691234567")
        '691234567'
        >>> normalize_phone("6 91 23 45 67")
        '691234567'
        >>> normalize_phone(None)
    """
    if phone is None or (isinstance(phone, float) and np.isnan(phone)):
        return None

    phone = str(phone).strip()

    # Supprimer tous les caractères non numériques
    digits = re.sub(r"[^\d]", "", phone)

    # Supprimer le préfixe international camerounais
    if digits.startswith("00237"):
        digits = digits[5:]
    elif digits.startswith("237"):
        digits = digits[3:]

    # Garder les 9 premiers chiffres (format camerounais)
    digits = digits[:9]

    # Validation : doit commencer par 6 et avoir 9 chiffres
    if len(digits) == 9 and digits.startswith("6"):
        return digits

    return None


def normalize_city(city: Optional[str]) -> Optional[str]:
    """
    Normalise le nom de ville (casse, espaces, accents).

    Args:
        city: Nom de ville brut.

    Returns:
        Nom normalisé avec majuscule initiale, ou None.

    Example:
        >>> normalize_city("  douala ")
        'Douala'
        >>> normalize_city("YAOUNDE")
        'Yaoundé'
    """
    if city is None or (isinstance(city, float) and np.isnan(city)):
        return None

    city = str(city).strip().lower()

    city_map = {
        "douala": "Douala",
        "yaounde": "Yaoundé",
        "yaoundé": "Yaoundé",
        "bafoussam": "Bafoussam",
    }

    return city_map.get(city, city.title())


def normalize_status(status: Optional[str]) -> Optional[str]:
    """
    Normalise le statut de commande vers les valeurs canoniques.

    Mapping : livré → delivered, en_retard → late,
              annulé → cancelled, en_cours → in_progress

    Args:
        status: Statut brut.

    Returns:
        Statut normalisé en anglais, ou None.

    Example:
        >>> normalize_status("Livré")
        'delivered'
        >>> normalize_status("en retard")
        'late'
    """
    if status is None or (isinstance(status, float) and np.isnan(status)):
        return None

    status_clean = (
        str(status)
        .strip()
        .lower()
        .replace("é", "e")
        .replace("è", "e")
    )

    # Recherche directe dans le mapping
    for key, value in STATUS_MAPPING.items():
        key_normalized = key.lower().replace("é", "e").replace("è", "e")
        if status_clean == key_normalized:
            return value

    # Recherche par sous-chaîne
    if "livr" in status_clean:
        return "delivered"
    elif "retard" in status_clean:
        return "late"
    elif "annul" in status_clean:
        return "cancelled"
    elif "cours" in status_clean:
        return "in_progress"

    return None


def normalize_category(category: Optional[str]) -> Optional[str]:
    """
    Normalise la catégorie produit.

    Args:
        category: Catégorie brute.

    Returns:
        Catégorie normalisée ou None.

    Example:
        >>> normalize_category("epicerie")
        'Épicerie'
        >>> normalize_category("PHARMACIE")
        'Pharmacie'
    """
    if category is None or (isinstance(category, float) and np.isnan(category)):
        return None

    cat_clean = str(category).strip().lower()
    return CATEGORY_MAPPING.get(cat_clean, category.strip().title())


def normalize_date(date_str: Optional[str]) -> Optional[pd.Timestamp]:
    """
    Parse et normalise une date dans des formats hétérogènes.

    Formats supportés :
        - YYYY-MM-DD HH:MM:SS
        - YYYY/MM/DD HH:MM
        - DD/MM/YYYY HH:MM
        - DD-MM-YYYY
        - MM/DD/YYYY (ambiguïté gérée par dayfirst=True)

    Args:
        date_str: Chaîne de date brute.

    Returns:
        Timestamp Pandas ou None si parsing impossible.
    """
    if date_str is None or (isinstance(date_str, float) and np.isnan(date_str)):
        return None

    date_str = str(date_str).strip()

    # Essayer plusieurs formats
    for fmt in [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y/%m/%d %H:%M",
        "%d/%m/%Y %H:%M:%S",
        "%d/%m/%Y %H:%M",
        "%d-%m-%Y %H:%M:%S",
        "%d-%m-%Y %H:%M",
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%d-%m-%Y",
    ]:
        try:
            return pd.Timestamp(pd.to_datetime(date_str, format=fmt))
        except (ValueError, TypeError):
            continue

    # Fallback : laisser pandas deviner
    try:
        return pd.Timestamp(pd.to_datetime(date_str, dayfirst=True))
    except Exception:
        return None


def detect_outliers_iqr(
    series: pd.Series, factor: float = 1.5
) -> pd.Series:
    """
    Détecte les valeurs aberrantes via la méthode IQR.

    La méthode IQR (Interquartile Range) définit les outliers comme
    les valeurs en dehors de [Q1 - factor*IQR, Q3 + factor*IQR].

    Justification mathématique :
        - IQR = Q3 - Q1 capture 50% central des données
        - Avec factor=1.5, les bornes couvrent ~99.3% des données
          pour une distribution normale
        - Les points au-delà sont considérés comme aberrants

    Args:
        series: Série numérique à analyser.
        factor: Multiplicateur IQR (défaut: 1.5, strict: 3.0).

    Returns:
        Série booléenne (True = outlier).

    Example:
        >>> s = pd.Series([10, 12, 11, 13, 100, 9, 14])
        >>> detect_outliers_iqr(s).sum()
        1
    """
    q1 = series.quantile(0.25)
    q3 = series.quantile(0.75)
    iqr = q3 - q1
    lower_bound = q1 - factor * iqr
    upper_bound = q3 + factor * iqr
    return (series < lower_bound) | (series > upper_bound)


def clean_orders(df: pd.DataFrame) -> pd.DataFrame:
    """
    Pipeline complet de nettoyage du dataset orders.

    Étapes :
        1. Normalisation des dates
        2. Normalisation des statuts
        3. Normalisation des villes
        4. Normalisation des catégories
        5. Traitement des montants négatifs/nuls
        6. Marquage des outliers delivery_time

    Args:
        df: DataFrame orders brut.

    Returns:
        DataFrame nettoyé avec colonnes supplémentaires.
    """
    df = df.copy()

    # 1. Dates
    df["order_date_clean"] = df["order_date"].apply(normalize_date)

    # 2. Statuts
    df["status_clean"] = df["status"].apply(normalize_status)

    # 3. Villes
    df["city_clean"] = df["city"].apply(normalize_city)

    # 4. Catégories
    df["category_clean"] = df["product_category"].apply(normalize_category)

    # 5. Montants : marquer les négatifs/nuls
    df["amount_valid"] = df["total_amount_xaf"].apply(
        lambda x: x if pd.notna(x) and x > 0 else np.nan
    )

    # 6. Outliers delivery_time
    valid_delivery = df["delivery_time_min"].dropna()
    if len(valid_delivery) > 0:
        df["delivery_outlier"] = False
        mask = df["delivery_time_min"].notna()
        df.loc[mask, "delivery_outlier"] = detect_outliers_iqr(
            df.loc[mask, "delivery_time_min"]
        )

    return df


def clean_customers(df: pd.DataFrame) -> pd.DataFrame:
    """
    Pipeline complet de nettoyage du dataset customers.

    Étapes :
        1. Normalisation des téléphones
        2. Normalisation des villes
        3. Normalisation des dates d'inscription
        4. Cap du loyalty_score à [0, 100]
        5. Identification des doublons (par téléphone normalisé)

    Args:
        df: DataFrame customers brut.

    Returns:
        DataFrame nettoyé.
    """
    df = df.copy()

    # 1. Téléphones
    df["phone_clean"] = df["phone"].apply(normalize_phone)

    # 2. Villes
    df["city_clean"] = df["city"].apply(normalize_city)

    # 3. Dates
    df["registration_date_clean"] = df["registration_date"].apply(
        normalize_date
    )

    # 4. Loyalty score : cap à [0, 100]
    df["loyalty_score_clean"] = df["loyalty_score"].clip(
        lower=LOYALTY_SCORE_MIN, upper=LOYALTY_SCORE_MAX
    )

    # 5. Identifier les doublons par téléphone
    df["is_phone_duplicate"] = (
        df["phone_clean"].notna()
        & df.duplicated(subset=["phone_clean"], keep="first")
    )

    return df
