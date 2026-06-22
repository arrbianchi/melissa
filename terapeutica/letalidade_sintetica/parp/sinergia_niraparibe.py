"""
Sinergia Niraparibe — Calculadora de Letalidade Sintética para PARP Inibidores.

Calcula o efeito sinérgico de Niraparibe (PARP inibidor) em combinação com
agentes causadores de dano ao DNA, modulado pelo status BRCA1/BRCA2 e HRD.

Base científica:
    - BRCA1+ → sensibilidade 2.0x (deficiência de reparo por recombinação homóloga)
    - BRCA2+ → sensibilidade 1.5x
    - HRD+ → sensibilidade adicional 2.0x
    - BRCA1+ + HRD+ combinados → 4.0x (letalidade sintética maximizada)
    - Concentração farmacológica: Km = 1.2 uM (afinidade PARP1/2)

LMO: terapeutica-letalidade_sintetica-parp-sinergia_niraparibe
Fase: completude

Autor: PEMAP Team
Data: 2026-04-27
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ResultadoSinergia:
    """Resultado do cálculo de sinergia para PARP inibidores."""

    sensibilidade_total: float  # Multiplicador de sensibilidade (1.0 = basal)
    mortalidade_fracao: float  # Fração de células tumorais que morrem por ciclo
    sinergia_brca: float  # Contribuição de BRCA1/2
    sinergia_hrd: float  # Contribuição de HRD
    sinergia_dose: float  # Contribuição da dose/concentração
    validado: bool  # True quando BRCA1+ AND HRD+ (Fase 03 validada)
    justificativa: str = ""
    detalhes: dict = field(default_factory=dict)


class SinergiaNiraparibe:
    """Calculadora de sinergia para Niraparibe (PARP inibidor).

    Niraparibe inibe PARP1 e PARP2, aprisionando-os em sítios de dano ao DNA.
    Em células deficientes em recombinação homóloga (BRCA-mutadas ou HRD+),
    isto resulta em letalidade sintética: o dano não pode ser reparado e a
    célula entra em apoptose.

    Parâmetros farmacológicos:
        - Km (PARP1): 1.2 uM
        - Concentração clínica padrão: 1.0-2.0 uM
        - IC50 (células BRCA+): 0.05 uM
        - IC50 (células BRCA-): 5.0 uM (100x menos sensíveis)
    """

    # Constantes farmacológicas
    KM_PARP1 = 1.2  # uM — afinidade de Niraparibe por PARP1
    IC50_BRCA_POSITIVO = 0.05  # uM — células BRCA-mutadas
    IC50_BRCA_NEGATIVO = 5.0  # uM — células BRCA-wildtype
    CONCENTRACAO_CLINICA_PADRAO = 1.5  # uM
    MORTALIDADE_BASE = 0.01  # 1% por ciclo sem tratamento

    def calcular_sinergia(
        self,
        brca1_status: str = "negativo",
        brca2_status: str = "negativo",
        hrd_score: float = 0.0,
        hrd_status: str = "negativo",
        concentracao_um: float = CONCENTRACAO_CLINICA_PADRAO,
        tp53_status: str = "wildtype",
    ) -> ResultadoSinergia:
        """Calcular o efeito sinérgico do Niraparibe.

        Args:
            brca1_status: "positivo" ou "negativo"
            brca2_status: "positivo" ou "negativo"
            hrd_score: Score HRD (0-100, escala clássica)
            hrd_status: "positivo" ou "negativo"
            concentracao_um: Concentração de Niraparibe em micromolar (uM)
            tp53_status: "wildtype", "mutante_bialelico", "mutante_heterozigoto"

        Returns:
            ResultadoSinergia com sensibilidade total, mortalidade e detalhes.
        """
        brca1_pos = brca1_status.lower() in ("positivo", "mutante", "positive")
        brca2_pos = brca2_status.lower() in ("positivo", "mutante", "positive")
        hrd_pos = hrd_status.lower() in ("positivo", "positive") or hrd_score >= 42.0

        # 1. Sinergia por BRCA status
        sinergia_brca = 1.0
        if brca1_pos:
            sinergia_brca *= 2.0  # BRCA1+ → 2.0x
        if brca2_pos:
            sinergia_brca *= 1.5  # BRCA2+ → 1.5x

        # 2. Sinergia por HRD
        sinergia_hrd = 1.0
        if hrd_pos:
            sinergia_hrd = 2.0  # HRD+ → 2.0x adicional

        # 3. Sinergia por dose (modelo de Michaelis-Menten)
        # Quanto maior a concentração, maior a inibição de PARP
        sinergia_dose = concentracao_um / (self.KM_PARP1 + concentracao_um)

        # 4. Sensibilidade total combinada
        sensibilidade_total = sinergia_brca * sinergia_hrd

        # 5. Validar Fase 03 (BRCA1+ AND HRD+)
        validado = brca1_pos and hrd_pos

        # 6. Calcular mortalidade fracional
        # Modelo: mortalidade = base * sensibilidade * fator_dose
        # Para células BRCA+: IC50 muito baixo → alta mortalidade
        # Para células BRCA-: IC50 alto → baixa mortalidade
        if brca1_pos or brca2_pos:
            ic50 = self.IC50_BRCA_POSITIVO
        else:
            ic50 = self.IC50_BRCA_NEGATIVO

        # Mortalidade usando equação Hill (n=1)
        mortalidade_fracao = (
            self.MORTALIDADE_BASE
            * sensibilidade_total
            * (concentracao_um / (ic50 + concentracao_um))
        )
        # Limitar a 95% (nunca 100% — resistência mínima)
        mortalidade_fracao = min(mortalidade_fracao, 0.95)

        # 7. Justificativa
        partes = []
        if brca1_pos:
            partes.append("BRCA1+ (sensibilidade 2.0x)")
        if brca2_pos:
            partes.append("BRCA2+ (sensibilidade 1.5x)")
        if hrd_pos:
            partes.append(f"HRD+ (score={hrd_score:.1f}, sensibilidade 2.0x)")
        if not partes:
            partes.append("Sem mutações BRCA/HRD (sensibilidade basal)")

        justificativa = (
            f"Niraparibe {concentracao_um:.1f} uM — "
            + ", ".join(partes)
            + f" — Sensibilidade total: {sensibilidade_total:.1f}x"
        )
        if validado:
            justificativa += " — FASE 03 VALIDADA (letalidade sintética maximizada)"

        return ResultadoSinergia(
            sensibilidade_total=sensibilidade_total,
            mortalidade_fracao=mortalidade_fracao,
            sinergia_brca=sinergia_brca,
            sinergia_hrd=sinergia_hrd,
            sinergia_dose=sinergia_dose,
            validado=validado,
            justificativa=justificativa,
            detalhes={
                "brca1_positivo": brca1_pos,
                "brca2_positivo": brca2_pos,
                "hrd_positivo": hrd_pos,
                "hrd_score": hrd_score,
                "concentracao_um": concentracao_um,
                "ic50_usado": ic50,
                "km_parp1": self.KM_PARP1,
                "tp53_status": tp53_status,
            },
        )

    def calcular_para_perfil(self, perfil) -> ResultadoSinergia:
        """Calcular sinergia a partir de um PerfilPaciente.

        Args:
            perfil: Instância de PerfilPaciente com dados genômicos.

        Returns:
            ResultadoSinergia calculado.
        """
        from pemap.paciente.perfil import StatusBRCA, StatusHRD, TipoMutacaoTP53

        brca1 = (
            "positivo"
            if perfil.genomicos.brca1 == StatusBRCA.POSITIVO
            else "negativo"
        )
        brca2 = (
            "positivo"
            if perfil.genomicos.brca2 == StatusBRCA.POSITIVO
            else "negativo"
        )
        hrd = (
            "positivo"
            if perfil.genomicos.hrd_status == StatusHRD.POSITIVO
            else "negativo"
        )

        tp53_map = {
            TipoMutacaoTP53.SEM_MUTACAO: "wildtype",
            TipoMutacaoTP53.MUTANTE_BIALÉLICO: "mutante_bialelico",
            TipoMutacaoTP53.MUTANTE_HETEROZIGOTO: "mutante_heterozigoto",
        }
        tp53 = tp53_map.get(perfil.genomicos.tp53, "wildtype")

        return self.calcular_sinergia(
            brca1_status=brca1,
            brca2_status=brca2,
            hrd_score=perfil.genomicos.hrd_score,
            hrd_status=hrd,
            concentracao_um=self.CONCENTRACAO_CLINICA_PADRAO,
            tp53_status=tp53,
        )


def calcular_sinergia_niraparibe(
    brca1_status: str = "negativo",
    brca2_status: str = "negativo",
    hrd_score: float = 0.0,
    hrd_status: str = "negativo",
    concentracao_um: float = SinergiaNiraparibe.CONCENTRACAO_CLINICA_PADRAO,
) -> ResultadoSinergia:
    """Função de conveniência para calcular sinergia de Niraparibe.

    Args:
        brca1_status: "positivo" ou "negativo"
        brca2_status: "positivo" ou "negativo"
        hrd_score: Score HRD numérico
        hrd_status: "positivo" ou "negativo"
        concentracao_um: Concentração em uM

    Returns:
        ResultadoSinergia com o efeito sinérgico calculado.
    """
    calc = SinergiaNiraparibe()
    return calc.calcular_sinergia(
        brca1_status=brca1_status,
        brca2_status=brca2_status,
        hrd_score=hrd_score,
        hrd_status=hrd_status,
        concentracao_um=concentracao_um,
    )
