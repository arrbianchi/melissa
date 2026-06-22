"""
LMO - Léxico Modular de Observação
====================================

In-code observability system that mirrors the YAML LMO files.
Each module has a RegistroLMO that tracks its phase (início → meio → completude),
bifurcations, and events throughout the pipeline execution.
"""

from __future__ import annotations

import yaml
from datetime import datetime
from pathlib import Path
from typing import Any, Optional
from pydantic import BaseModel, Field


class EventoLMO(BaseModel):
    """A single observability event logged during module execution."""

    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())
    descricao: str
    dados: dict[str, Any] = Field(default_factory=dict)


class Bifurcacao(BaseModel):
    """A decision point where the pipeline state changes based on patient data.

    Example: BRCA1 wildtype → BRCA1+ (PARP sensitivity 2.0x → 4.0x)
    """

    ponto: str  # e.g., "BRCA1+ → HRD+"
    condicao_anterior: str
    condicao_nova: str
    impacto: str  # e.g., "PARP sensitivity 2.0x → 4.0x"
    data: str = Field(default_factory=lambda: datetime.now().isoformat().split("T")[0])


class RegistroLMO:
    """In-code LMO record for a pipeline module.

    This mirrors the YAML LMO files in LMO/modulo/ and provides
    programmatic observability for each module's lifecycle.
    """

    def __init__(
        self,
        modulo: str,
        construcao: str,
        fase: str = "início",
        dominio: str = "pemap.etfactura.guaranicolaborativo",
        interacao: int = 1,
        observador: str = "hablarcon.marvila@gmail.com",
    ):
        """
        Args:
            modulo: Module name (e.g., "alpha_genome")
            construcao: Construction name (e.g., "leitura-vcf")
            fase: Current phase ("início", "meio", "completude")
            dominio: LMO domain
            interacao: Interaction number (increments on each new interaction)
            observador: Observer email
        """
        self.dominio = dominio
        self.modulo = modulo
        self.construcao = construcao
        self.interacao = interacao
        self.observador = observador
        self.fase = fase
        self.bifurcacoes: list[Bifurcacao] = []
        self.eventos: list[EventoLMO] = []
        self.timestamp_ultima_atualizacao = datetime.now().isoformat()

    def atualizar_fase(self, nova_fase: str) -> None:
        """Update the LMO phase (início → meio → completude).

        Args:
            nova_fase: One of "início", "meio", "completude"
        """
        fases_validas = ["início", "meio", "completude"]
        if nova_fase not in fases_validas:
            raise ValueError(
                f"Fase inválida: {nova_fase}. Deve ser uma de: {fases_validas}"
            )
        fase_idx = {"início": 0, "meio": 1, "completude": 2}
        if fase_idx.get(nova_fase, 0) < fase_idx.get(self.fase, 0):
            raise ValueError(
                f"Não é possível regredir de '{self.fase}' para '{nova_fase}'"
            )
        self.fase = nova_fase
        self.timestamp_ultima_atualizacao = datetime.now().isoformat()

    def registrar_bifurcacao(self, bif: Bifurcacao) -> None:
        """Register a bifurcation (decision point) in this module's execution."""
        self.bifurcacoes.append(bif)
        self.timestamp_ultima_atualizacao = datetime.now().isoformat()

    def registrar_evento(self, descricao: str, dados: Optional[dict] = None) -> None:
        """Log an observability event."""
        evento = EventoLMO(descricao=descricao, dados=dados or {})
        self.eventos.append(evento)
        self.timestamp_ultima_atualizacao = datetime.now().isoformat()

    def para_dict(self) -> dict[str, Any]:
        """Serialize to dictionary matching YAML LMO format."""
        return {
            "dominio": self.dominio,
            "modulo": self.modulo,
            "construcao": self.construcao,
            "interação": self.interacao,
            "observador": self.observador,
            "fase": self.fase,
            "bifurcacoes": [b.model_dump() for b in self.bifurcacoes],
            "eventos": [e.model_dump() for e in self.eventos],
            "timestamp_ultima_atualizacao": self.timestamp_ultima_atualizacao,
        }

    def para_yaml(self, caminho: str | Path) -> None:
        """Save this LMO record to a YAML file."""
        caminho = Path(caminho)
        caminho.parent.mkdir(parents=True, exist_ok=True)
        with open(caminho, "w", encoding="utf-8") as f:
            yaml.dump(self.para_dict(), f, allow_unicode=True, default_flow_style=False)

    def __repr__(self) -> str:
        return (
            f"RegistroLMO(modulo='{self.modulo}', "
            f"construcao='{self.construcao}', fase='{self.fase}')"
        )


class ConstrucaoLMO:
    """Static helper to load/create LMO constructions from YAML files."""

    @staticmethod
    def carregar(caminho_yaml: str | Path) -> RegistroLMO:
        """Load an LMO record from a YAML file.

        Args:
            caminho_yaml: Path to the YAML LMO file

        Returns:
            RegistroLMO instance
        """
        caminho_yaml = Path(caminho_yaml)
        if not caminho_yaml.exists():
            raise FileNotFoundError(f"Arquivo LMO não encontrado: {caminho_yaml}")

        with open(caminho_yaml, "r", encoding="utf-8") as f:
            dados = yaml.safe_load(f)

        registro = RegistroLMO(
            modulo=dados.get("modulo", "desconhecido"),
            construcao=dados.get("construcao", "desconhecido"),
            fase=dados.get("status", dados.get("fase", "início")),
            dominio=dados.get("dominio", "pemap.etfactura.guaranicolaborativo"),
            interacao=dados.get("interação", dados.get("interacao", 1)),
            observador=dados.get("observador", "hablarcon.marvila@gmail.com"),
        )

        # Load bifurcacoes if present
        for bif_data in dados.get("bifurcacoes", []):
            registro.bifurcacoes.append(Bifurcacao(**bif_data))

        return registro

    @staticmethod
    def salvar(registro: RegistroLMO, caminho: str | Path) -> None:
        """Save an LMO record to a YAML file."""
        registro.para_yaml(caminho)
