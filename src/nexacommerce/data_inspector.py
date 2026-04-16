"""
Module d'inspection et d'audit qualité des données NexaCommerce.

Fournit des fonctions d'inspection utilisant les paradigmes
fonctionnels (map, filter, reduce) pour produire des rapports
structurés sur la qualité des données.
"""

from functools import reduce
from typing import Any

import numpy as np
import pandas as pd


def inspect_dataset(df: pd.DataFrame, name: str = "dataset") -> dict[str, Any]:
    """
    Retourne un rapport structuré d'inspection d'un DataFrame.

    Utilise les paradigmes fonctionnels (map, filter) pour analyser
    les types, valeurs nulles, doublons et statistiques de base.

    Args:
        df: DataFrame à inspecter.
        name: Nom du dataset (pour le rapport).

    Returns:
        Dictionnaire structuré contenant :
            - metadata : dimensions, taille mémoire
            - types : types de chaque colonne
            - missing : colonnes avec valeurs manquantes
            - duplicates : nombre de doublons
            - summary : statistiques descriptives

    Example:
        >>> import pandas as pd
        >>> df = pd.DataFrame({"a": [1, 2, None], "b": ["x", "x", "y"]})
        >>> report = inspect_dataset(df, "test")
        >>> report["metadata"]["n_rows"]
        3
    """
    report = {
        "name": name,
        "metadata": _get_metadata(df),
        "types": _get_types(df),
        "missing": _get_missing(df),
        "duplicates": _get_duplicates(df),
        "unique_counts": _get_unique_counts(df),
        "summary": _get_summary(df),
    }
    return report


def _get_metadata(df: pd.DataFrame) -> dict[str, Any]:
    """Extrait les métadonnées du DataFrame."""
    return {
        "n_rows": len(df),
        "n_cols": len(df.columns),
        "columns": list(df.columns),
        "memory_mb": round(df.memory_usage(deep=True).sum() / 1024**2, 2),
    }


def _get_types(df: pd.DataFrame) -> dict[str, str]:
    """
    Retourne le type de chaque colonne.

    Utilise map() pour transformer les types en chaînes lisibles.
    """
    return dict(
        map(
            lambda col: (col, str(df[col].dtype)),
            df.columns,
        )
    )


def _get_missing(df: pd.DataFrame) -> dict[str, dict[str, Any]]:
    """
    Identifie les colonnes avec des valeurs manquantes.

    Utilise filter() pour ne garder que les colonnes problématiques
    et map() pour calculer les statistiques.
    """
    null_counts = df.isnull().sum()

    # filter : garder uniquement les colonnes avec des valeurs manquantes
    cols_with_nulls = list(
        filter(lambda col: null_counts[col] > 0, df.columns)
    )

    # map : calculer count et pourcentage pour chaque colonne
    return dict(
        map(
            lambda col: (
                col,
                {
                    "count": int(null_counts[col]),
                    "percentage": round(
                        null_counts[col] / len(df) * 100, 2
                    ),
                },
            ),
            cols_with_nulls,
        )
    )


def _get_duplicates(df: pd.DataFrame) -> dict[str, Any]:
    """
    Détecte les doublons dans le DataFrame.

    Complexité algorithmique : O(n * m)
    où n = nombre de lignes, m = nombre de colonnes.

    La détection de doublons par pandas utilise en interne un hashing
    de chaque ligne (O(m) par ligne) puis une comparaison via
    dictionnaire/set (O(1) amorti par lookup). La complexité totale
    est donc O(n * m) en temps et O(n) en mémoire pour le set de
    hashes.

    Pour un dataset de 12 500 lignes × 12 colonnes, cela reste
    très performant. Une approche naïve (comparaison paire à paire)
    serait O(n² * m), ce qui serait prohibitif pour de grands
    datasets.
    """
    n_duplicates = int(df.duplicated().sum())
    n_total = len(df)

    return {
        "total_duplicates": n_duplicates,
        "percentage": round(n_duplicates / n_total * 100, 2) if n_total > 0 else 0,
        "is_clean": n_duplicates == 0,
    }


def _get_unique_counts(df: pd.DataFrame) -> dict[str, int]:
    """Nombre de valeurs uniques par colonne via map()."""
    return dict(
        map(lambda col: (col, int(df[col].nunique())), df.columns)
    )


def _get_summary(df: pd.DataFrame) -> dict[str, dict[str, float]]:
    """
    Statistiques descriptives pour les colonnes numériques.

    Utilise filter() pour sélectionner les colonnes numériques
    et map() pour produire les statistiques.
    """
    numeric_cols = list(
        filter(
            lambda col: pd.api.types.is_numeric_dtype(df[col]),
            df.columns,
        )
    )

    def col_stats(col: str) -> tuple[str, dict[str, float]]:
        series = df[col].dropna()
        if len(series) == 0:
            return col, {}
        return col, {
            "mean": round(float(series.mean()), 2),
            "median": round(float(series.median()), 2),
            "std": round(float(series.std()), 2),
            "min": round(float(series.min()), 2),
            "max": round(float(series.max()), 2),
            "q25": round(float(series.quantile(0.25)), 2),
            "q75": round(float(series.quantile(0.75)), 2),
        }

    return dict(map(col_stats, numeric_cols))


def print_inspection_report(report: dict[str, Any]) -> None:
    """
    Affiche un rapport d'inspection formaté dans la console.

    Args:
        report: Rapport généré par inspect_dataset().
    """
    meta = report["metadata"]
    print(f"\n{'='*60}")
    print(f"  RAPPORT D'INSPECTION : {report['name']}")
    print(f"{'='*60}")
    print(f"  Lignes : {meta['n_rows']:,} | Colonnes : {meta['n_cols']}")
    print(f"  Mémoire : {meta['memory_mb']} MB")

    print(f"\n{'─'*60}")
    print("  TYPES DE DONNÉES")
    for col, dtype in report["types"].items():
        print(f"    {col:<25s} → {dtype}")

    missing = report["missing"]
    if missing:
        print(f"\n{'─'*60}")
        print("  VALEURS MANQUANTES")
        for col, info in missing.items():
            print(
                f"    {col:<25s} → {info['count']:>5,} "
                f"({info['percentage']:.1f}%)"
            )
    else:
        print("\n  ✓ Aucune valeur manquante")

    dup = report["duplicates"]
    print(f"\n{'─'*60}")
    print("  DOUBLONS")
    print(f"    Total : {dup['total_duplicates']:,} ({dup['percentage']:.1f}%)")

    print(f"\n{'='*60}\n")


def compute_quality_score(report: dict[str, Any]) -> float:
    """
    Calcule un score de qualité global (0-100) à partir du rapport.

    Utilise reduce() pour agréger les métriques de qualité.

    Critères (pondération égale) :
        - Complétude : % de valeurs non nulles
        - Unicité : absence de doublons complets
        - Couverture : % de colonnes sans valeurs manquantes

    Args:
        report: Rapport généré par inspect_dataset().

    Returns:
        Score de qualité entre 0 et 100.
    """
    meta = report["metadata"]
    missing = report["missing"]
    duplicates = report["duplicates"]

    # Complétude : moyenne du % de non-nulls par colonne
    if meta["n_cols"] > 0:
        missing_pcts = [
            info["percentage"] for info in missing.values()
        ]
        completeness = 100 - (
            reduce(lambda a, b: a + b, missing_pcts, 0) / meta["n_cols"]
        )
    else:
        completeness = 100.0

    # Unicité
    uniqueness = 100 - duplicates["percentage"]

    # Couverture : % de colonnes sans valeurs manquantes
    clean_cols = meta["n_cols"] - len(missing)
    coverage = (clean_cols / meta["n_cols"] * 100) if meta["n_cols"] > 0 else 100

    score = round((completeness + uniqueness + coverage) / 3, 1)
    return score
