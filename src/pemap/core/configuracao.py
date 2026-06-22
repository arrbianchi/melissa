"""
Layered configuration system.

4-layer merge: constants → module defaults → patient overrides → user config
"""

from __future__ import annotations

import copy
import yaml
from pathlib import Path
from typing import Any, Optional


class ConfiguracaoCamadas:
    """4-layer configuration merge system.

    Layers (later layers override earlier):
        1. Constantes: Hardcoded scientific constants
        2. Defaults de módulos: config/parametros_gemeo_digital.yaml
        3. Overrides do paciente: Patient-specific values
        4. Config do usuário: From --config flag
    """

    def __init__(
        self,
        caminho_config_padrao: Optional[str | Path] = None,
        overrides_paciente: Optional[dict] = None,
        config_usuario: Optional[dict] = None,
    ):
        """
        Args:
            caminho_config_padrao: Path to the default YAML config file
            overrides_paciente: Patient-specific overrides dict
            config_usuario: User-provided config dict (highest priority)
        """
        self._constantes = self._carregar_constantes()
        self._defaults_modulos = self._carregar_defaults_modulos(caminho_config_padrao)
        self._overrides_paciente = overrides_paciente or {}
        self._config_usuario = config_usuario or {}
        self._config_mesclada: Optional[dict] = None

    def _carregar_constantes(self) -> dict[str, Any]:
        """Layer 1: Hardcoded scientific constants."""
        return {
            "constantes": {
                "pressao_osmotica_tumor_mmhg": 40,
                "densidade_celular_tumor_mm3": 1e7,
                "volume_medio_celula_um3": 4000,
                "metabolismo_basal_atp_h": 1.0,
                "taxa_divisao_tumor_h": 0.03,
            }
        }

    def _carregar_defaults_modulos(self, caminho: Optional[str | Path]) -> dict[str, Any]:
        """Layer 2: Module defaults from YAML config file."""
        if caminho is None:
            # Try to find the default config
            base_dir = Path(__file__).parent.parent.parent.parent
            caminho = base_dir / "config" / "parametros_gemeo_digital.yaml"

        caminho = Path(caminho)
        if caminho.exists():
            with open(caminho, "r", encoding="utf-8") as f:
                return yaml.safe_load(f) or {}
        return {}

    def definir_overrides_paciente(self, overrides: dict[str, Any]) -> None:
        """Set patient-specific overrides (Layer 3)."""
        self._overrides_paciente = overrides
        self._config_mesclada = None  # Force re-merge

    def definir_config_usuario(self, config: dict[str, Any]) -> None:
        """Set user config (Layer 4, highest priority)."""
        self._config_usuario = config
        self._config_mesclada = None  # Force re-merge

    def mesclar(self) -> dict[str, Any]:
        """Deep merge all layers. Later layers override earlier ones."""
        if self._config_mesclada is not None:
            return self._config_mesclada

        resultado: dict[str, Any] = {}
        for camada in [
            self._constantes,
            self._defaults_modulos,
            self._overrides_paciente,
            self._config_usuario,
        ]:
            resultado = self._deep_merge(resultado, copy.deepcopy(camada))

        self._config_mesclada = resultado
        return resultado

    @staticmethod
    def _deep_merge(base: dict, overlay: dict) -> dict:
        """Recursively merge overlay into base."""
        for chave, valor in overlay.items():
            if (
                chave in base
                and isinstance(base[chave], dict)
                and isinstance(valor, dict)
            ):
                base[chave] = ConfiguracaoCamadas._deep_merge(base[chave], valor)
            else:
                base[chave] = valor
        return base

    def obter(self, chave: str, padrao: Any = None) -> Any:
        """Dotted-key access to merged config.

        Example: obter('morpheus.rigidez.rigidez_basal_kpa')
        """
        config = self.mesclar()
        chaves = chave.split(".")
        valor = config

        for c in chaves:
            if isinstance(valor, dict):
                valor = valor.get(c, padrao)
            else:
                return padrao

        return valor

    def obter_dict(self, chave: str) -> dict[str, Any]:
        """Get a sub-dictionary from the merged config."""
        config = self.mesclar()
        chaves = chave.split(".")
        valor = config

        for c in chaves:
            if isinstance(valor, dict):
                valor = valor.get(c, {})
            else:
                return {}

        return valor if isinstance(valor, dict) else {}

    def para_dict(self) -> dict[str, Any]:
        """Return the fully merged configuration."""
        return self.mesclar()
