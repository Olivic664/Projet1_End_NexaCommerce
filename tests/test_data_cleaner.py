"""
Tests unitaires pour le module data_cleaner.
"""

import numpy as np
import pandas as pd
import pytest

from nexacommerce.data_cleaner import (
    detect_outliers_iqr,
    normalize_category,
    normalize_city,
    normalize_date,
    normalize_phone,
    normalize_status,
)


class TestNormalizePhone:
    """Tests pour la normalisation des numéros de téléphone."""

    def test_local_format(self):
        assert normalize_phone("691234567") == "691234567"

    def test_international_plus(self):
        assert normalize_phone("+237691234567") == "691234567"

    def test_international_no_plus(self):
        assert normalize_phone("237691234567") == "691234567"

    def test_with_dashes(self):
        assert normalize_phone("237-691-234-567") == "691234567"

    def test_with_spaces(self):
        assert normalize_phone("6 91 23 45 67") == "691234567"

    def test_with_parentheses(self):
        assert normalize_phone("(+237) 691234567") == "691234567"

    def test_double_zero_prefix(self):
        assert normalize_phone("00237691234567") == "691234567"

    def test_none_input(self):
        assert normalize_phone(None) is None

    def test_nan_input(self):
        assert normalize_phone(float("nan")) is None

    def test_invalid_too_short(self):
        assert normalize_phone("12345") is None

    def test_long_malformed_phone(self):
        """Test d'un numéro avec bruit supplémentaire."""
        result = normalize_phone("00237 6 33581357 10 61 59")
        assert result == "633581357"


class TestNormalizeCity:
    """Tests pour la normalisation des villes."""

    def test_lowercase(self):
        assert normalize_city("douala") == "Douala"

    def test_uppercase(self):
        assert normalize_city("YAOUNDE") == "Yaoundé"

    def test_with_spaces(self):
        assert normalize_city("  douala  ") == "Douala"

    def test_none(self):
        assert normalize_city(None) is None

    def test_bafoussam(self):
        assert normalize_city("bafoussam") == "Bafoussam"


class TestNormalizeStatus:
    """Tests pour la normalisation des statuts."""

    def test_livre_accent(self):
        assert normalize_status("livré") == "delivered"

    def test_livre_upper(self):
        assert normalize_status("LIVRE") == "delivered"

    def test_en_retard(self):
        assert normalize_status("en_retard") == "late"

    def test_en_retard_space(self):
        assert normalize_status("en retard") == "late"

    def test_annule(self):
        assert normalize_status("Annulé") == "cancelled"

    def test_en_cours(self):
        assert normalize_status("En_cours") == "in_progress"

    def test_none(self):
        assert normalize_status(None) is None


class TestNormalizeCategory:
    """Tests pour la normalisation des catégories."""

    def test_epicerie_no_accent(self):
        assert normalize_category("epicerie") == "Épicerie"

    def test_pharmacie_upper(self):
        assert normalize_category("PHARMACIE") == "Pharmacie"

    def test_none(self):
        assert normalize_category(None) is None


class TestNormalizeDate:
    """Tests pour la normalisation des dates."""

    def test_iso_format(self):
        result = normalize_date("2024-06-07 14:31:00")
        assert result is not None
        assert result.year == 2024
        assert result.month == 6

    def test_slash_format(self):
        result = normalize_date("2024/04/20 18:56")
        assert result is not None
        assert result.year == 2024

    def test_dd_mm_yyyy(self):
        result = normalize_date("07/06/2024 14:31")
        assert result is not None

    def test_none(self):
        assert normalize_date(None) is None


class TestOutlierDetection:
    """Tests pour la détection d'outliers via IQR."""

    def test_detects_obvious_outlier(self):
        s = pd.Series([10, 12, 11, 13, 100, 9, 14])
        outliers = detect_outliers_iqr(s)
        assert outliers.iloc[4]  # 100 est un outlier

    def test_no_outlier_in_normal_data(self):
        s = pd.Series([10, 11, 12, 13, 14])
        outliers = detect_outliers_iqr(s)
        assert outliers.sum() == 0

    def test_strict_factor(self):
        s = pd.Series([10, 12, 11, 13, 30, 9, 14])
        # Avec factor=3, 30 n'est plus un outlier
        outliers = detect_outliers_iqr(s, factor=3.0)
        assert outliers.sum() == 0
