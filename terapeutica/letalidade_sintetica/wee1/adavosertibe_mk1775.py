"""
Adavosertibe (MK-1775 / AZD1775) — Calculadora de Inibição de WEE1.

Calcula a eficiência do inibidor de WEE1 Adavosertibe em células tumorais
com mutações em TP53, explorando letalidade sintética via abolição do
checkpoint G2/M.

Base científica:
    - WEE1 regula o checkpoint G2/M via fosforilação de CDK1 (Tyr15)
    - Células TP53-mutantes dependem exclusivamente do checkpoint G2/M
      (perderam o checkpoint G1/S)
    - Inibição de WEE1 em TP53-mutante → entrada prematura em mitose → morte
    - TP53 mutante bialélico → eficiência base 0.25 (25% de morte por ciclo)
    - TP53 mutante heterozigoto → eficiência base 0.15
    - TP53 wildtype → eficiência base 0.05 (efeito mínimo)
    - Concentração clínica: 2.0 uM (Km WEE1 = 0.78 uM)

LMO: terapeutica-letalidade_sintetica-wee1-adavosertibe_mk1775
Fase: completude

Autor: PEMAP Team
Data: 2026-04-27
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ResultadoWEE1:
    """Resultado do cálculo de eficiência do inibidor de WEE1."""

    eficiencia: float  # Fração de células que morrem por ciclo (0-1)
    eficiencia_base: float  # Eficiência dependente apenas de TP53
    fator_dose: float  # Fator de dose (Michaelis-Menten)
    tp53_dependente: bool  # True se TP53 mutado (sensibilidade aumentada)
    justificativa: str = ""
    detalhes: dict = field(default_factory=dict)


class Adavosertibe:
    """Calculadora de eficiência para Adavosertibe (MK-1775 / AZD1775).

    Adavosertibe é um inibidor seletivo de WEE1 que abole o checkpoint G2/M.
    Em células TP53-mutantes (que perderam o checkpoint G1/S), a inibição
    de WEE1 força a entrada prematura em mitose com DNA danificado,
    resultando em morte celular por "mitotic catastrophe".

    Parâmetros farmacológicos:
        - Km (WEE1): 0.78 uM
        - Concentração clínica padrão: 2.0 uM
        - Eficiência base TP53 bialélico: 0.25 (25% morte/ciclo)
        - Eficiência base TP53 heterozigoto: 0.15
        - Eficiência base TP53 wildtype: 0.05
    """

    # Constantes farmacológicas
    KM_WEE1 = 0.78  # uM — afinidade de Adavosertibe por WEE1
    CONCENTRACAO_CLINICA_PADRAO = 2.0  # uM

    # Eficiências base por status TP53
    EFICIENCIA_TP53_BIALÉLICO = 0.25
    EFICIENCIA_TP53_HETEROZIGOTO = 0.15
    EFICIENCIA_TP53_WILDTYPE = 0.05

    def calcular_eficiencia(
        self,
        tp53_status: str = "wildtype",
        concentracao_um: float = CONCENTRACAO_CLINICA_PADRAO,
    ) -> float:
        """Calcular eficiência do Adavosertibe baseado em TP53 e dose.

        Args:
            tp53_status: "wildtype", "mutante_bialelico", "mutante_heterozigoto"
            concentracao_um: Concentração em micromolar (uM)

        Returns:
            Eficiência como fração (0.0 a 1.0) de células que morrem por ciclo.
        """
        resultado = self.calcular_detalhado(tp53_status, concentracao_um)
        return resultado.eficiencia

    def calcular_detalhado(
        self,
        tp53_status: str = "wildtype",
        concentracao_um: float = CONCENTRACAO_CLINICA_PADRAO,
    ) -> ResultadoWEE1:
        """Calcular eficiência detalhada do Adavosertibe.

        Args:
            tp53_status: "wildtype", "mutante_bialelico", "mutante_heterozigoto"
            concentracao_um: Concentração em micromolar (uM)

        Returns:
            ResultadoWEE1 com eficiência, fator de dose e justificativa.
        """
        tp53 = tp53_status.lower().replace("é", "e").replace("á", "a")

        # 1. Eficiência base por status TP53
        if "bial" in tp53:
            eficiencia_base = self.EFICIENCIA_TP53_BIALÉLICO
            tp53_desc = "TP53 mutante bialélico"
            tp53_dependente = True
        elif "heter" in tp53:
            eficiencia_base = self.EFICIENCIA_TP53_HETEROZIGOTO
            tp53_desc = "TP53 mutante heterozigoto"
            tp53_dependente = True
        else:
            eficiencia_base = self.EFICIENCIA_TP53_WILDTYPE
            tp53_desc = "TP53 wildtype"
            tp53_dependente = False

        # 2. Fator de dose (Michaelis-Menten)
        fator_dose = concentracao_um / (self.KM_WEE1 + concentracao_um)

        # 3. Eficiência final = base * fator_dose
        eficiencia = eficiencia_base * fator_dose
        # Limitar a 0.90 (nunca 100% — resistência mínima)
        eficiencia = min(eficiencia, 0.90)

        # 4. Justificativa
        if tp53_dependente:
            justificativa = (
                f"Adavosertibe {concentracao_um:.1f} uM — {tp53_desc} — "
                f"Checkpoint G2/M abolido (letalidade sintética) — "
                f"eficiência base {eficiencia_base:.2f} × dose {fator_dose:.3f} = "
                f"{eficiencia:.4f}"
            )
        else:
            justificativa = (
                f"Adavosertibe {concentracao_um:.1f} uM — {tp53_desc} — "
                f"Checkpoint G1/S funcional (efeito mínimo) — "
                f"eficiência base {eficiencia_base:.2f} × dose {fator_dose:.3f} = "
                f"{eficiencia:.4f}"
            )

        return ResultadoWEE1(
            eficiencia=eficiencia,
            eficiencia_base=eficiencia_base,
            fator_dose=fator_dose,
            tp53_dependente=tp53_dependente,
            justificativa=justificativa,
            detalhes={
                "tp53_status": tp53_status,
                "concentracao_um": concentracao_um,
                "km_wee1": self.KM_WEE1,
                "tp53_desc": tp53_desc,
            },
        )

    def calcular_para_perfil(self, perfil) -> ResultadoWEE1:
        """Calcular eficiência a partir de um PerfilPaciente.

        Args:
            perfil: Instância de PerfilPaciente com dados genômicos.

        Returns:
            ResultadoWEE1 calculado.
        """
        from pemap.paciente.perfil import TipoMutacaoTP53

        tp53_map = {
            TipoMutacaoTP53.SEM_MUTACAO: "wildtype",
            TipoMutacaoTP53.MUTANTE_BIALÉLICO: "mutante_bialelico",
            TipoMutacaoTP53.MUTANTE_HETEROZIGOTO: "mutante_heterozigoto",
        }
        tp53 = tp53_map.get(perfil.genomicos.tp53, "wildtype")

        return self.calcular_detalhado(
            tp53_status=tp53,
            concentracao_um=self.CONCENTRACAO_CLINICA_PADRAO,
        )


def calcular_eficiencia_adavosertibe(
    tp53_status: str = "wildtype",
    concentracao_um: float = Adavosertibe.CONCENTRACAO_CLINICA_PADRAO,
) -> float:
    """Função de conveniência para calcular eficiência de Adavosertibe.

    Args:
        tp53_status: "wildtype", "mutante_bialelico", "mutante_heterozigoto"
        concentracao_um: Concentração em uM

    Returns:
        Eficiência como fração (0.0 a 1.0).
    """
    calc = Adavosertibe()
    return calc.calcular_eficiencia(tp53_status, concentracao_um)
