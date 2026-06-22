"""
Generic patient profile system using Pydantic v2.

Replaces the hardcoded GenotipoMelissa with a generic PerfilPaciente
that can represent any patient, not just Melissa Caetano.
"""

from __future__ import annotations

import json
from enum import Enum
from pathlib import Path
from typing import Any, Optional

import yaml
from pydantic import BaseModel, Field


class TipoMutacaoTP53(str, Enum):
    """TP53 mutation status."""
    SEM_MUTACAO = "sem_mutacao"
    MUTANTE_BIALÉLICO = "mutante_bialelico"
    MUTANTE_HETEROZIGOTO = "mutante_heterozigoto"


class StatusBRCA(str, Enum):
    """BRCA1/BRCA2 status."""
    NEGATIVO = "negativo"
    POSITIVO = "positivo"


class StatusHRD(str, Enum):
    """HRD (Homologous Recombination Deficiency) status."""
    NEGATIVO = "negativo"
    POSITIVO = "positivo"


class VarianteGenomica(BaseModel):
    """A genomic variant extracted from VCF or lab report."""

    gene: str
    cromossomo: int
    posicao: int
    ref: str
    alt: str
    mudanca_proteica: str = ""
    consequencia: str = ""
    impacto_vep: str = ""
    frequencia_alelica: float = 0.0
    cobertura: int = 0


class DadosDemograficos(BaseModel):
    """Patient demographic information."""

    nome: Optional[str] = None  # Optional for privacy
    idade: int = 0
    sexo: str = "F"
    peso_kg: Optional[float] = None
    altura_cm: Optional[float] = None


class DadosGenomicos(BaseModel):
    """Patient genomic data."""

    tp53: TipoMutacaoTP53 = TipoMutacaoTP53.SEM_MUTACAO
    tp53_mutacao: Optional[str] = None  # e.g., "R248Q"
    tp53_variante: Optional[VarianteGenomica] = None

    brca1: StatusBRCA = StatusBRCA.NEGATIVO
    brca2: StatusBRCA = StatusBRCA.NEGATIVO
    brca1_variante: Optional[VarianteGenomica] = None
    brca2_variante: Optional[VarianteGenomica] = None

    hrd_score: float = 0.0
    hrd_status: StatusHRD = StatusHRD.NEGATIVO
    hrd_componentes: dict[str, Any] = Field(default_factory=dict)

    variantes: list[VarianteGenomica] = Field(default_factory=list)

    @property
    def parp_sensibilidade(self) -> float:
        """Calculate PARP inhibitor sensitivity multiplier.

        BRCA1+ → 2.0x
        HRD+ → additional 2.0x
        Combined BRCA1+ + HRD+ → 4.0x
        """
        sens = 1.0
        if self.brca1 == StatusBRCA.POSITIVO:
            sens *= 2.0
        if self.brca2 == StatusBRCA.POSITIVO:
            sens *= 1.5
        if self.hrd_status == StatusHRD.POSITIVO:
            sens *= 2.0
        return sens

    @property
    def pdl1_percentual(self) -> float:
        """Calculate PD-L1 expression percentage based on TP53 status.

        TP53 biallelic mutation → PD-L1 = 85% (immune evasion)
        TP53 heterozygous → PD-L1 = 50%
        No TP53 mutation → PD-L1 = 5% (basal)
        """
        if self.tp53 == TipoMutacaoTP53.MUTANTE_BIALÉLICO:
            return 85.0
        elif self.tp53 == TipoMutacaoTP53.MUTANTE_HETEROZIGOTO:
            return 50.0
        return 5.0


class DadosClinicos(BaseModel):
    """Patient clinical data."""

    diagnostico: str = "HGSOC"
    estadiamento: Optional[str] = None
    ca125_inicial: Optional[float] = None
    tratamentos_anteriores: list[str] = Field(default_factory=list)
    comorbidades: list[str] = Field(default_factory=list)
    cirurgia_realizada: bool = False
    quimioterapia_ativa: bool = False


class PerfilPaciente(BaseModel):
    """Complete patient profile for the PEMAP pipeline.

    This is the generic input to the pipeline — it can represent
    any patient, not just Melissa Caetano.
    """

    id: str
    demograficos: DadosDemograficos = Field(default_factory=DadosDemograficos)
    genomicos: DadosGenomicos = Field(default_factory=DadosGenomicos)
    clinicos: DadosClinicos = Field(default_factory=DadosClinicos)
    laboratoriais: dict[str, float] = Field(default_factory=dict)
    metadados: dict[str, Any] = Field(default_factory=dict)

    @classmethod
    def de_json(cls, caminho: str | Path) -> "PerfilPaciente":
        """Load patient profile from a JSON file."""
        caminho = Path(caminho)
        with open(caminho, "r", encoding="utf-8") as f:
            dados = json.load(f)
        return cls(**dados)

    @classmethod
    def de_yaml(cls, caminho: str | Path) -> "PerfilPaciente":
        """Load patient profile from a YAML file."""
        caminho = Path(caminho)
        with open(caminho, "r", encoding="utf-8") as f:
            dados = yaml.safe_load(f)
        return cls(**dados)

    def para_yaml(self, caminho: str | Path) -> None:
        """Save patient profile to a YAML file."""
        caminho = Path(caminho)
        caminho.parent.mkdir(parents=True, exist_ok=True)
        with open(caminho, "w", encoding="utf-8") as f:
            yaml.dump(
                self.model_dump(),
                f,
                allow_unicode=True,
                default_flow_style=False,
            )

    def para_json(self, caminho: str | Path) -> None:
        """Save patient profile to a JSON file."""
        caminho = Path(caminho)
        caminho.parent.mkdir(parents=True, exist_ok=True)
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump(self.model_dump(), f, indent=2, ensure_ascii=False)

    @property
    def parp_sensibilidade(self) -> float:
        """Convenience access to PARP sensitivity."""
        return self.genomicos.parp_sensibilidade

    @property
    def pdl1_percentual(self) -> float:
        """Convenience access to PD-L1 percentage."""
        return self.genomicos.pdl1_percentual

    @property
    def fase03_validada(self) -> bool:
        """Whether Phase 03 (synthetic lethality) is clinically validated.

        Validated when BRCA1+ AND HRD+ (PARP sensitivity ≥ 4.0x)
        """
        return (
            self.genomicos.brca1 == StatusBRCA.POSITIVO
            and self.genomicos.hrd_status == StatusHRD.POSITIVO
        )
