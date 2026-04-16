"""
Tests unitaires pour le module data_loader.

Couvre : chargement CSV, gestion d'erreurs, cache, générateurs.
"""

import tempfile
from pathlib import Path

import pandas as pd
import pytest

from nexacommerce.data_loader import DataLoadError, DataLoader


@pytest.fixture
def sample_csv(tmp_path):
    """Crée un fichier CSV temporaire pour les tests."""
    csv_content = "id,name,value\n1,Alice,100\n2,Bob,200\n3,Charlie,300\n"
    csv_file = tmp_path / "sample.csv"
    csv_file.write_text(csv_content, encoding="utf-8")
    return tmp_path, csv_file


@pytest.fixture
def loader_with_data(sample_csv):
    """DataLoader configuré avec le répertoire temporaire."""
    data_dir, _ = sample_csv
    return DataLoader(data_dir=data_dir)


class TestDataLoader:
    """Tests pour la classe DataLoader."""

    def test_load_csv_success(self, sample_csv):
        """Test du chargement réussi d'un fichier CSV."""
        data_dir, _ = sample_csv
        loader = DataLoader(data_dir=data_dir)
        df = loader.load_csv("sample")
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 3
        assert list(df.columns) == ["id", "name", "value"]

    def test_load_csv_file_not_found(self, tmp_path):
        """Test que DataLoadError est levée si le fichier n'existe pas."""
        loader = DataLoader(data_dir=tmp_path)
        with pytest.raises(DataLoadError, match="introuvable"):
            loader.load_csv("nonexistent")

    def test_load_csv_cache(self, sample_csv):
        """Test que le cache fonctionne correctement."""
        data_dir, _ = sample_csv
        loader = DataLoader(data_dir=data_dir)
        df1 = loader.load_csv("sample")
        df2 = loader.load_csv("sample", use_cache=True)
        # Les DataFrames sont des copies, pas le même objet
        assert df1 is not df2
        assert df1.equals(df2)

    def test_load_csv_no_cache(self, sample_csv):
        """Test du chargement sans cache."""
        data_dir, _ = sample_csv
        loader = DataLoader(data_dir=data_dir)
        loader.load_csv("sample")
        # Forcer le rechargement
        df = loader.load_csv("sample", use_cache=False)
        assert len(df) == 3

    def test_iter_chunks_generator(self, sample_csv):
        """Test que iter_chunks retourne un générateur fonctionnel."""
        data_dir, _ = sample_csv
        loader = DataLoader(data_dir=data_dir)
        chunks = list(loader.iter_chunks("sample", chunksize=2))
        assert len(chunks) == 2  # 3 lignes / 2 = 2 chunks
        assert len(chunks[0]) == 2
        assert len(chunks[1]) == 1

    def test_get_row_count(self, sample_csv):
        """Test du comptage de lignes."""
        data_dir, _ = sample_csv
        loader = DataLoader(data_dir=data_dir)
        assert loader.get_row_count("sample") == 3

    def test_clear_cache(self, sample_csv):
        """Test du vidage du cache."""
        data_dir, _ = sample_csv
        loader = DataLoader(data_dir=data_dir)
        loader.load_csv("sample")
        assert "sample" in loader._cache
        loader.clear_cache()
        assert len(loader._cache) == 0

    def test_repr(self, sample_csv):
        """Test de la représentation string."""
        data_dir, _ = sample_csv
        loader = DataLoader(data_dir=data_dir)
        assert "DataLoader" in repr(loader)
