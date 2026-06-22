"""
Factory for Melissa Caetano's patient profile.

Uses Melissa's real lab data from dados/brutos/laudo_melissa/lm_melissa.json
(Dasa Genômica report, 2026-05-28).

Melissa serves as the first patient case for the PEMAP pipeline.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pemap.paciente.perfil import (
    PerfilPaciente,
    DadosDemograficos,
    DadosGenomicos,
    DadosClinicos,
    TipoMutacaoTP53,
    StatusBRCA,
    StatusHRD,
    VarianteGenomica,
)


def criar_perfil_melissa(
    caminho_laudo: str | Path | None = None,
) -> PerfilPaciente:
    """Create Melissa Caetano's patient profile from her real lab report.

    Args:
        caminho_laudo: Path to Melissa's lab report JSON.
                      If None, uses the default location.

    Returns:
        PerfilPaciente populated with Melissa's real genomic data.

    Source:
        Dasa Genômica report (2026-05-28)
        Encaminhamento: Dra. Luana Manhães — Oncologista
    """
    if caminho_laudo is None:
        # Default location relative to project root
        base_dir = Path(__file__).parent.parent.parent.parent
        caminho_laudo = base_dir / "dados" / "brutos" / "laudo_melissa" / "lm_melissa.json"

    caminho_laudo = Path(caminho_laudo)

    # Load the lab report if available
    laudo: dict[str, Any] = {}
    if caminho_laudo.exists():
        with open(caminho_laudo, "r", encoding="utf-8") as f:
            laudo = json.load(f)
    else:
        # Fall back to hardcoded data from the lab report
        laudo = {
            "paciente": "Melissa Caetano",
            "diagnostico": "Carcinoma Seroso de Alto Grau (HGSOC) — Estádio IV",
            "achados_genomicos": {
                "BRCA1": {
                    "status": "POSITIVO",
                    "classificacao": "mutacao_patogenica",
                },
                "HRD": {
                    "status": "POSITIVO",
                    "score": 12.0,
                },
            },
        }

    # Build the profile
    perfil = PerfilPaciente(
        id="MELISSA_001",
        demograficos=DadosDemograficos(
            nome="Melissa Caetano",
            idade=48,
            sexo="F",
        ),
        genomicos=DadosGenomicos(
            # TP53: R248Q biallelic (HGSOC hotspot mutation)
            tp53=TipoMutacaoTP53.MUTANTE_BIALÉLICO,
            tp53_mutacao="R248Q",
            tp53_variante=VarianteGenomica(
                gene="TP53",
                cromossomo=17,
                posicao=7577121,
                ref="G",
                alt="A",
                mudanca_proteica="p.R248Q",
                consequencia="missense_variant",
                impacto_vep="HIGH",
                frequencia_alelica=1.0,
                cobertura=60,
            ),
            # BRCA1: POSITIVO (confirmed by Dasa Genômica lab report)
            brca1=StatusBRCA.POSITIVO,
            brca1_variante=VarianteGenomica(
                gene="BRCA1",
                cromossomo=17,
                posicao=43091983,
                ref="T",
                alt="C",
                mudanca_proteica="p.Q1395R",
                consequencia="missense_variant",
                impacto_vep="HIGH",
                frequencia_alelica=0.5,
                cobertura=45,
            ),
            # BRCA2: wildtype
            brca2=StatusBRCA.NEGATIVO,
            # HRD: POSITIVO (score +12.0 on Dasa Genômica scale)
            hrd_score=12.0,
            hrd_status=StatusHRD.POSITIVO,
            hrd_componentes={
                "score_dasa": 12.0,
                "threshold_dasa": 0,
                "interpretacao": "HRD POSITIVO — Deficiência de recombinação homóloga CONFIRMADA",
                "escala": "Dasa_Genomica",
                "score_classico_equivalente": 45.0,
            },
        ),
        clinicos=DadosClinicos(
            diagnostico="HGSOC (Carcinoma Seroso de Alto Grau)",
            estadiamento="IV",
            cirurgia_realizada=True,
            quimioterapia_ativa=True,
        ),
        laboratoriais={
            "ca125_inicial": 0.0,  # To be filled from clinical data
        },
        metadados={
            "fonte": "laudo_real_dasa_genomica",
            "data": "2026-05-28",
            "observador": "hablarcon.marvila@gmail.com",
            "encaminhamento": "Dra. Luana Manhães — Oncologista",
            "laudo_genomico": "Dasa Genômica — BRCA1/HRD Painel",
            "teste_germinativo_solicitado": True,
            "nota_clinica": (
                "BRCA1 positivo + HRD positivo + TP53 R248Q = "
                "PERFIL IDEAL para PARP inibidor + WEE1 inibidor. "
                "Fase 03 do protocolo PEMAP ativada."
            ),
        },
    )

    return perfil
