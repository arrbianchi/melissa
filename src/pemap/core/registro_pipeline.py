"""
Pipeline execution audit trail.

Records the execution trace: start time, end time, module order, statuses, errors.
Can serialize to JSON for audit purposes.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from pemap.core.status import StatusModulo


class RegistroPipeline:
    """Audit trail for a pipeline execution."""

    def __init__(self):
        self.inicio: str = ""
        self.fim: str = ""
        self.modulos: list[dict[str, Any]] = []
        self._sucesso_global: bool = True

    def iniciar(self) -> None:
        """Mark the start of pipeline execution."""
        self.inicio = datetime.now().isoformat()
        self.modulos = []
        self._sucesso_global = True

    def registrar_modulo(self, nome: str, status: StatusModulo) -> None:
        """Record a module's execution status."""
        self.modulos.append(
            {
                "nome": nome,
                "status": str(status),
                "fase_lmo": status.fase_lmo,
                "timestamp": datetime.now().isoformat(),
            }
        )
        if status == StatusModulo.FALHOU:
            self._sucesso_global = False

    def finalizar(self) -> None:
        """Mark the end of pipeline execution."""
        self.fim = datetime.now().isoformat()

    @property
    def sucesso(self) -> bool:
        """Whether all modules completed successfully."""
        return self._sucesso_global

    @property
    def duracao_s(self) -> float:
        """Total pipeline duration in seconds."""
        if not self.inicio or not self.fim:
            return 0.0
        inicio_dt = datetime.fromisoformat(self.inicio)
        fim_dt = datetime.fromisoformat(self.fim)
        return (fim_dt - inicio_dt).total_seconds()

    def para_dict(self) -> dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "inicio": self.inicio,
            "fim": self.fim,
            "duracao_s": self.duracao_s,
            "sucesso": self.sucesso,
            "modulos": self.modulos,
        }

    def para_json(self, caminho: str | Path | None = None) -> str:
        """Serialize to JSON string, optionally saving to file.

        Args:
            caminho: If provided, save to this file path

        Returns:
            JSON string
        """
        json_str = json.dumps(self.para_dict(), indent=2, ensure_ascii=False)
        if caminho:
            caminho = Path(caminho)
            caminho.parent.mkdir(parents=True, exist_ok=True)
            with open(caminho, "w", encoding="utf-8") as f:
                f.write(json_str)
        return json_str

    def __repr__(self) -> str:
        n_concluidos = sum(
            1 for m in self.modulos if m["status"] == str(StatusModulo.CONCLUIDO)
        )
        return (
            f"RegistroPipeline(modulos={len(self.modulos)}, "
            f"concluidos={n_concluidos}, sucesso={self.sucesso})"
        )
