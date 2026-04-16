"""
Tests unitaires pour le module data_inspector.
"""

import numpy as np
import pandas as pd
import pytest

from nexacommerce.data_inspector import (
    compute_quality_score,
    inspect_dataset,
)


@pytest.fixture
def sample_df():
    """DataFrame de test avec des impuretés connues."""
    return pd.DataFrame(
        {
            "id": [1, 2, 3, 4, 5],
            "name": ["Alice", "Bob", None, "Diana", "Eve"],
            "value": [100.0, 200.0, np.nan, 400.0, 500.0],
            "city": ["Douala", "Douala", "Yaoundé", "Yaoundé", "Douala"],
        }
    )


@pytest.fixture
def clean_df():
    """DataFrame sans aucune impureté."""
    return pd.DataFrame(
        {
            "id": [1, 2, 3],
            "name": ["A", "B", "C"],
            "score": [10.0, 20.0, 30.0],
        }
    )


class TestInspectDataset:
    """Tests pour la fonction inspect_dataset."""

    def test_report_structure(self, sample_df):
        """Test que le rapport contient toutes les clés attendues."""
        report = inspect_dataset(sample_df, "test")
        expected_keys = {
            "name", "metadata", "types", "missing",
            "duplicates", "unique_counts", "summary",
        }
        assert set(report.keys()) == expected_keys

    def test_metadata_rows_cols(self, sample_df):
        """Test des métadonnées dimensionnelles."""
        report = inspect_dataset(sample_df)
        assert report["metadata"]["n_rows"] == 5
        assert report["metadata"]["n_cols"] == 4

    def test_missing_detection(self, sample_df):
        """Test de la détection des valeurs manquantes."""
        report = inspect_dataset(sample_df)
        missing = report["missing"]
        assert "name" in missing
        assert "value" in missing
        assert missing["name"]["count"] == 1
        assert missing["value"]["count"] == 1

    def test_no_missing_on_clean_data(self, clean_df):
        """Test qu'un DataFrame propre n'a pas de valeurs manquantes."""
        report = inspect_dataset(clean_df)
        assert len(report["missing"]) == 0

    def test_duplicates_detection(self):
        """Test de la détection des doublons."""
        df_with_dups = pd.DataFrame(
            {"a": [1, 1, 2], "b": ["x", "x", "y"]}
        )
        report = inspect_dataset(df_with_dups)
        assert report["duplicates"]["total_duplicates"] == 1

    def test_summary_numeric_only(self, sample_df):
        """Test que le summary ne contient que les colonnes numériques."""
        report = inspect_dataset(sample_df)
        summary_keys = set(report["summary"].keys())
        # id et value sont numériques
        assert "id" in summary_keys
        assert "value" in summary_keys
        assert "name" not in summary_keys
        assert "city" not in summary_keys

    def test_quality_score_range(self, sample_df):
        """Test que le score de qualité est entre 0 et 100."""
        report = inspect_dataset(sample_df)
        score = compute_quality_score(report)
        assert 0 <= score <= 100

    def test_quality_score_perfect(self, clean_df):
        """Test qu'un DataFrame parfait a un score de 100."""
        report = inspect_dataset(clean_df)
        score = compute_quality_score(report)
        assert score == 100.0
