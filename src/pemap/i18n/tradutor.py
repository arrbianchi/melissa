"""
Multilingual translation system for PEMAP.

Supports Portuguese (pt), English (en), and Spanish (es).
Uses YAML catalogs for easy extension to additional languages.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


class Tradutor:
    """Multilingual translator using YAML catalogs.

    Usage:
        t = Tradutor("en")
        print(t.t("pipeline.iniciando"))
        print(t.t("pipeline.modulo_concluido", modulo="genomica", tempo=1.5))
    """

    CATALOGOS_DIR = Path(__file__).parent / "catalogos"
    IDIOMAS_SUPORTADOS = ["pt", "en", "es"]

    def __init__(self, idioma: str = "pt"):
        """
        Args:
            idioma: Language code ("pt", "en", "es")
        """
        if idioma not in self.IDIOMAS_SUPORTADOS:
            raise ValueError(
                f"Idioma não suportado: {idioma}. "
                f"Disponíveis: {self.IDIOMAS_SUPORTADOS}"
            )
        self.idioma = idioma
        self._catalogo = self._carregar_catalogo(idioma)

    def _carregar_catalogo(self, idioma: str) -> dict[str, Any]:
        """Load a YAML catalog file for the given language."""
        caminho = self.CATALOGOS_DIR / f"{idioma}.yaml"
        if not caminho.exists():
            # Fall back to Portuguese
            caminho = self.CATALOGOS_DIR / "pt.yaml"
        with open(caminho, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}

    def t(self, chave: str, **kwargs) -> str:
        """Translate a key with optional format arguments.

        Args:
            chave: Dotted key path (e.g., "pipeline.iniciando")
            **kwargs: Format arguments for the translated string

        Returns:
            Translated string, or the key itself if not found
        """
        valor = self._buscar_chave(chave)
        if valor is None:
            return chave

        if isinstance(valor, str) and kwargs:
            try:
                return valor.format(**kwargs)
            except (KeyError, ValueError):
                return valor
        return str(valor)

    def _buscar_chave(self, chave: str) -> Any:
        """Navigate the catalog dict using a dotted key path."""
        partes = chave.split(".")
        valor = self._catalogo
        for parte in partes:
            if isinstance(valor, dict):
                valor = valor.get(parte)
            else:
                return None
        return valor

    @classmethod
    def idiomas_disponiveis(cls) -> list[str]:
        """Return list of supported language codes."""
        return cls.IDIOMAS_SUPORTADOS

    def __repr__(self) -> str:
        return f"Tradutor(idioma='{self.idioma}')"
