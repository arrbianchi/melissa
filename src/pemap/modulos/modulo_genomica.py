"""
Pipeline module: Genomics (Alpha Genome).

Wraps the existing leitor_vcf.py and adapter_vivarium.py to:
- Read patient genomic data (VCF or lab report)
- Calibrate simulation parameters (PD-L1, PARP sensitivity)
- Output calibrated parameters for downstream modules
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from pemap.core.contexto import ContextoPipeline, ResultadoModulo
from pemap.core.modulo_base import ModuloPEMAP
from pemap.paciente.bridge_genotipo import GenotipoBridge


class ModuloGenomica(ModuloPEMAP):
    """Genomics module: reads and calibrates patient genomic data.

    Input: PerfilPaciente (with genomic data)
    Output: Calibrated parameters (PD-L1%, PARP sensitivity, etc.)
    """

    nome = "genomica"
    versao = "1.0.0"
    descricao = "Genômica (Alpha Genome) — leitura e calibração"
    depende_de: list[str] = []
    entrada_schema = {"perfil_paciente": "PerfilPaciente"}
    saida_schema = {
        "pdl1_percentual": "float",
        "parp_sensibilidade": "float",
        "tp53_status": "str",
        "brca1_status": "str",
        "hrd_score": "float",
    }

    def __init__(self):
        super().__init__()

    def inicializar(self, contexto: ContextoPipeline) -> None:
        """Initialize the genomics module."""
        self.log_evento("Inicializando módulo de genômica")

    def executar(self, contexto: ContextoPipeline) -> ResultadoModulo:
        """Execute genomic analysis and calibration."""
        perfil = contexto.perfil_paciente
        if perfil is None:
            return ResultadoModulo(
                sucesso=False,
                erro="PerfilPaciente não encontrado no contexto",
            )

        self.log_evento(
            "Analisando perfil genômico",
            {
                "tp53": str(perfil.genomicos.tp53),
                "brca1": str(perfil.genomicos.brca1),
                "hrd_status": str(perfil.genomicos.hrd_status),
            },
        )

        # Register bifurcation if BRCA1+ and HRD+
        if perfil.fase03_validada:
            self.registrar_bifurcacao(
                ponto="BRCA1+ + HRD+ → PARP 4.0x",
                anterior="BRCA wildtype, PARP 1.0x",
                nova="BRCA1 POSITIVO + HRD POSITIVO",
                impacto=f"PARP sensibilidade {perfil.parp_sensibilidade}x",
            )

        # Try to use the legacy adapter for backward compatibility
        try:
            genotipo = GenotipoBridge.para_genotipo_melissa(perfil)
            # Try to use adapter_vivarium
            project_root = Path(__file__).parent.parent.parent.parent
            if str(project_root) not in sys.path:
                sys.path.insert(0, str(project_root))
            sys.path.insert(0, str(project_root / "genomica" / "alpha_genoma"))

            try:
                from adapter_vivarium import calibrar_vivarium, ParametrosVivarium

                params = calibrar_vivarium(genotipo)
                pdl1 = params.pdl1_percentual
                parp_sens = params.parp_sensibilidade
                self.log_evento("Adapter vivarium aplicado com sucesso")
            except (ImportError, Exception):
                # Fall back to profile-based calculation
                pdl1 = perfil.pdl1_percentual
                parp_sens = perfil.parp_sensibilidade
        except Exception:
            # Fall back to profile-based calculation
            pdl1 = perfil.pdl1_percentual
            parp_sens = perfil.parp_sensibilidade

        dados = {
            "pdl1_percentual": pdl1,
            "parp_sensibilidade": parp_sens,
            "parp_candidato": parp_sens >= 2.0,
            "tp53_status": str(perfil.genomicos.tp53),
            "tp53_mutacao": perfil.genomicos.tp53_mutacao,
            "brca1_status": str(perfil.genomicos.brca1),
            "brca2_status": str(perfil.genomicos.brca2),
            "hrd_score": perfil.genomicos.hrd_score,
            "hrd_status": str(perfil.genomicos.hrd_status),
            "fase03_validada": perfil.fase03_validada,
        }

        self.log_evento("Genômica calibrada", dados)

        return ResultadoModulo(sucesso=True, dados=dados)
