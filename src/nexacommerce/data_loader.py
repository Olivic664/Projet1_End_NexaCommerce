"""
Module de chargement des données NexaCommerce.

Fournit une classe DataLoader utilisant des générateurs et des
compréhensions pour charger les fichiers CSV de manière robuste
avec gestion d'erreurs complète.

Complexité :
    - load_csv() : O(n) où n = nombre de lignes du fichier
    - load_all_datasets() : O(n * k) où k = nombre de fichiers
"""

import logging
from pathlib import Path
from typing import Generator, Optional

import pandas as pd

from nexacommerce.config import (
    CSV_ENCODING,
    CSV_SEPARATOR,
    DATASET_FILES,
)

logger = logging.getLogger(__name__)


class DataLoadError(Exception):
    """Exception levée lors d'une erreur de chargement des données."""

    pass


class DataLoader:
    """
    Chargeur de données NexaCommerce.

    Utilise des classes et du code Pythonique (générateurs,
    compréhensions) pour charger les fichiers CSV avec gestion
    robuste des erreurs.

    Attributes:
        data_dir: Répertoire contenant les fichiers CSV.
        encoding: Encodage des fichiers (défaut: utf-8).
        separator: Séparateur CSV (défaut: ',').

    Example:
        >>> loader = DataLoader()
        >>> orders = loader.load_csv("orders")
        >>> all_data = loader.load_all_datasets()
    """

    def __init__(
        self,
        data_dir: Optional[Path] = None,
        encoding: str = CSV_ENCODING,
        separator: str = CSV_SEPARATOR,
    ):
        self.data_dir = data_dir or Path(DATASET_FILES["orders"]).parent
        self.encoding = encoding
        self.separator = separator
        self._cache: dict[str, pd.DataFrame] = {}

    def _resolve_path(self, name: str) -> Path:
        """
        Résout le chemin d'un fichier à partir de son nom logique.

        Args:
            name: Nom logique du dataset (ex: 'orders', 'customers').

        Returns:
            Chemin absolu vers le fichier CSV.

        Raises:
            DataLoadError: Si le nom n'est pas reconnu ou le fichier absent.
        """
        if name in DATASET_FILES:
            path = DATASET_FILES[name]
        else:
            path = self.data_dir / f"{name}.csv"

        if not path.exists():
            raise DataLoadError(
                f"Fichier introuvable : {path}. "
                f"Vérifiez que les données sont dans {self.data_dir}"
            )
        return path

    def load_csv(
        self, name: str, use_cache: bool = True, **kwargs
    ) -> pd.DataFrame:
        """
        Charge un fichier CSV en DataFrame Pandas.

        Args:
            name: Nom logique du dataset ('orders', 'customers', etc.).
            use_cache: Si True, retourne le DataFrame en cache si disponible.
            **kwargs: Arguments supplémentaires passés à pd.read_csv().

        Returns:
            DataFrame contenant les données chargées.

        Raises:
            DataLoadError: En cas d'erreur de lecture du fichier.
        """
        if use_cache and name in self._cache:
            logger.info(f"Dataset '{name}' chargé depuis le cache.")
            return self._cache[name].copy()

        path = self._resolve_path(name)

        try:
            df = pd.read_csv(
                path,
                encoding=self.encoding,
                sep=self.separator,
                low_memory=False,
                **kwargs,
            )
            self._cache[name] = df
            logger.info(
                f"Dataset '{name}' chargé : {len(df):,} lignes, "
                f"{len(df.columns)} colonnes."
            )
            return df.copy()

        except UnicodeDecodeError as e:
            raise DataLoadError(
                f"Erreur d'encodage pour '{name}' ({self.encoding}): {e}"
            )
        except pd.errors.ParserError as e:
            raise DataLoadError(f"Erreur de parsing CSV pour '{name}': {e}")
        except Exception as e:
            raise DataLoadError(f"Erreur inattendue pour '{name}': {e}")

    def load_all_datasets(self) -> dict[str, pd.DataFrame]:
        """
        Charge tous les datasets configurés.

        Returns:
            Dictionnaire {nom: DataFrame} de tous les datasets.

        Example:
            >>> loader = DataLoader()
            >>> data = loader.load_all_datasets()
            >>> data.keys()
            dict_keys(['orders', 'customers', 'order_items', 'couriers'])
        """
        return {name: self.load_csv(name) for name in DATASET_FILES}

    def iter_chunks(
        self, name: str, chunksize: int = 1000
    ) -> Generator[pd.DataFrame, None, None]:
        """
        Générateur qui lit un CSV par morceaux (chunked reading).

        Utile pour les très grands fichiers qui ne tiennent pas en mémoire.
        Complexité mémoire : O(chunksize) au lieu de O(n).

        Args:
            name: Nom logique du dataset.
            chunksize: Nombre de lignes par chunk.

        Yields:
            DataFrames de taille chunksize.

        Example:
            >>> loader = DataLoader()
            >>> for chunk in loader.iter_chunks("orders", chunksize=500):
            ...     print(f"Chunk: {len(chunk)} lignes")
        """
        path = self._resolve_path(name)
        try:
            reader = pd.read_csv(
                path,
                encoding=self.encoding,
                sep=self.separator,
                chunksize=chunksize,
                low_memory=False,
            )
            for chunk in reader:
                yield chunk
        except Exception as e:
            raise DataLoadError(
                f"Erreur lors de la lecture par chunks de '{name}': {e}"
            )

    def get_row_count(self, name: str) -> int:
        """
        Compte le nombre de lignes sans charger tout le fichier.

        Utilise un générateur pour compter ligne par ligne.
        Complexité : O(n) en temps, O(1) en mémoire.

        Args:
            name: Nom logique du dataset.

        Returns:
            Nombre de lignes (hors en-tête).
        """
        path = self._resolve_path(name)
        with open(path, "r", encoding=self.encoding) as f:
            return sum(1 for _ in f) - 1  # -1 pour l'en-tête

    def clear_cache(self) -> None:
        """Vide le cache des datasets chargés."""
        self._cache.clear()
        logger.info("Cache vidé.")

    def __repr__(self) -> str:
        cached = list(self._cache.keys())
        return (
            f"DataLoader(data_dir='{self.data_dir}', "
            f"cached={cached})"
        )
