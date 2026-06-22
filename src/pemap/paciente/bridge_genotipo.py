"""
Bridge between the new PerfilPaciente and the legacy GenotipoMelissa.

This allows existing code (adapter_vivarium.py, simular_pipeline_completo.py)
to work with the new generic patient profile system without modification.
"""

from __future__ import annotations

import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any

from pemap.paciente.perfil import (
    PerfilPaciente,
    TipoMutacaoTP53,
    StatusBRCA,
    StatusHRD,
    VarianteGenomica,
)


class GenotipoBridge:
    """Bridge between PerfilPaciente (new) and GenotipoMelissa (legacy).

    This enables backward compatibility: existing simulation code that
    expects GenotipoMelissa can receive a converted object from any
    PerfilPaciente.
    """

    @staticmethod
    def para_genotipo_melissa(perfil: PerfilPaciente) -> Any:
        """Convert a PerfilPaciente to a GenotipoMelissa object.

        This imports the legacy GenotipoMelissa class from the existing
        genomica/alpha_genoma/leitor_vcf.py module.

        Args:
            perfil: The new generic patient profile

        Returns:
            A GenotipoMelissa dataclass instance with equivalent data
        """
        # Import the legacy GenotipoMelissa
        GenotipoMelissa = _importar_genotipo_melissa()
        if GenotipoMelissa is None:
            # If import fails, create a simple dict-based substitute
            return _GenotipoSubstituto(perfil)

        # Map TP53
        tp53_status_map = {
            TipoMutacaoTP53.SEM_MUTACAO: "wildtype",
            TipoMutacaoTP53.MUTANTE_BIALÉLICO: "mutante_bialélico",
            TipoMutacaoTP53.MUTANTE_HETEROZIGOTO: "mutante_heterozigoto",
        }

        # Map BRCA
        brca_status_map = {
            StatusBRCA.NEGATIVO: "wildtype",
            StatusBRCA.POSITIVO: "mutante",
        }

        # Create the GenotipoMelissa instance
        genoma = GenotipoMelissa(paciente_id=perfil.id)

        # TP53
        genoma.tp53_mutacao = perfil.genomicos.tp53_mutacao
        genoma.tp53_status = tp53_status_map.get(
            perfil.genomicos.tp53, "wildtype"
        )
        if perfil.genomicos.tp53_variante:
            genoma.tp53_variante = _converter_variante(
                perfil.genomicos.tp53_variante
            )

        # BRCA1
        genoma.brca1_status = brca_status_map.get(
            perfil.genomicos.brca1, "wildtype"
        )
        if perfil.genomicos.brca1_variante:
            genoma.brca1_variante = _converter_variante(
                perfil.genomicos.brca1_variante
            )

        # BRCA2
        genoma.brca2_status = brca_status_map.get(
            perfil.genomicos.brca2, "wildtype"
        )
        if perfil.genomicos.brca2_variante:
            genoma.brca2_variante = _converter_variante(
                perfil.genomicos.brca2_variante
            )

        # HRD
        genoma.hrd_score = perfil.genomicos.hrd_score
        genoma.hrd_positivo = (
            perfil.genomicos.hrd_status == StatusHRD.POSITIVO
        )
        genoma.hrd_components = perfil.genomicos.hrd_componentes

        # Other variants
        genoma.variantes_alto_impacto = [
            _converter_variante(v) for v in perfil.genomicos.variantes
        ]

        # Metadata
        genoma.metadados = perfil.metadados

        return genoma


def _importar_genotipo_melissa():
    """Import the legacy GenotipoMelissa class from genomica/alpha_genoma/."""
    try:
        # Add project root to path if not already there
        project_root = Path(__file__).parent.parent.parent.parent
        if str(project_root) not in sys.path:
            sys.path.insert(0, str(project_root))

        from genomica.alpha_genoma.leitor_vcf import GenotipoMelissa
        return GenotipoMelissa
    except (ImportError, ModuleNotFoundError):
        return None


def _converter_variante(variante: VarianteGenomica) -> Any:
    """Convert a Pydantic VarianteGenomica to the legacy dataclass."""
    try:
        project_root = Path(__file__).parent.parent.parent.parent
        if str(project_root) not in sys.path:
            sys.path.insert(0, str(project_root))

        from genomica.alpha_genoma.leitor_vcf import VarianteGenomica as LegacyVariante

        return LegacyVariante(
            gene=variante.gene,
            cromossomo=variante.cromossomo,
            posicao=variante.posicao,
            ref=variante.ref,
            alt=variante.alt,
            mudanca_proteica=variante.mudanca_proteica,
            consequencia=variante.consequencia,
            impacto_vep=variante.impacto_vep,
            frequencia_alelica=variante.frequencia_alelica,
            cobertura=variante.cobertura,
        )
    except (ImportError, ModuleNotFoundError):
        # Return a simple dict if the legacy class isn't available
        return {
            "gene": variante.gene,
            "cromossomo": variante.cromossomo,
            "posicao": variante.posicao,
            "ref": variante.ref,
            "alt": variante.alt,
            "mudanca_proteica": variante.mudanca_proteica,
            "consequencia": variante.consequencia,
            "impacto_vep": variante.impacto_vep,
            "frequencia_alelica": variante.frequencia_alelica,
            "cobertura": variante.cobertura,
        }


class _GenotipoSubstituto:
    """Fallback substitute for GenotipoMelissa when the legacy module isn't available."""

    def __init__(self, perfil: PerfilPaciente):
        self.paciente_id = perfil.id
        self.tp53_mutacao = perfil.genomicos.tp53_mutacao
        self.tp53_status = _map_tp53_status(perfil.genomicos.tp53)
        self.brca1_status = _map_brca_status(perfil.genomicos.brca1)
        self.brca2_status = _map_brca_status(perfil.genomicos.brca2)
        self.hrd_score = perfil.genomicos.hrd_score
        self.hrd_positivo = perfil.genomicos.hrd_status == StatusHRD.POSITIVO
        self.hrd_components = perfil.genomicos.hrd_componentes
        self.variantes_alto_impacto = perfil.genomicos.variantes
        self.metadados = perfil.metadados

    def para_dict(self) -> dict[str, Any]:
        return {
            "paciente_id": self.paciente_id,
            "TP53": {"mutacao": self.tp53_mutacao, "status": self.tp53_status},
            "BRCA1": {"status": self.brca1_status},
            "BRCA2": {"status": self.brca2_status},
            "HRD": {
                "score": self.hrd_score,
                "positivo": self.hrd_positivo,
            },
        }


def _map_tp53_status(tp53: TipoMutacaoTP53) -> str:
    return {
        TipoMutacaoTP53.SEM_MUTACAO: "wildtype",
        TipoMutacaoTP53.MUTANTE_BIALÉLICO: "mutante_bialélico",
        TipoMutacaoTP53.MUTANTE_HETEROZIGOTO: "mutante_heterozigoto",
    }.get(tp53, "wildtype")


def _map_brca_status(brca: StatusBRCA) -> str:
    return {
        StatusBRCA.NEGATIVO: "wildtype",
        StatusBRCA.POSITIVO: "mutante",
    }.get(brca, "wildtype")
