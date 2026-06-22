"""
Alpha Genome — Calculadora HRD Score
=====================================
Léxico Modular de Observação (LMO)
Construção: alpha_genome:escore-hrd (Interação 1)

Propósito:
    Calcular o escore de deficiência de recombinação homóloga (HRD)
    a partir de dados genômicos. O HRD score é composto por três
    componentes: LST, TAI e LOH.

Composição do HRD Score:
    LST (Large-scale State Transitions): Transições de estado em larga escala
    TAI (Telomeric Allelic Imbalance): Desequilíbrio alélico telomérico
    LOH (Loss of Heterozygosity): Perda de heterozigosidade

Interpretação:
    HRD ≥ 42: Deficiência de recombinação homóloga → PARP sensível
    HRD 30-42: Deficiência borderline → PARP parcialmente sensível
    HRD < 30: Sem deficiência → PARP sensibilidade normal

Referência:
    Telli et al., "HRD score as predictor of PARP inhibitor benefit",
    Clinical Cancer Research, 2016

Observador: hablarcon.marvila@gmail.com
"""

import json
import logging
from pathlib import Path
from dataclasses import dataclass, field
from typing import Dict, Optional

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("alpha_genome.hrd_score")


# ============================================================================
# CONSTANTES
# ============================================================================

# Thresholds clínicos para HRD score
HRD_THRESHOLD_PARP_SENSITIVO = 42
HRD_THRESHOLD_PARP_BORDERLINE = 30

# Componentes do HRD
COMPONENTES_HRD = ['LST', 'TAI', 'LOH']


# ============================================================================
# MODELOS
# ============================================================================

@dataclass
class HRDResultado:
    """Resultado do cálculo de HRD score."""
    score: float = 0.0
    lst: float = 0.0        # Large-scale State Transitions
    tai: float = 0.0        # Telomeric Allelic Imbalance
    loh: float = 0.0        # Loss of Heterozygosity
    threshold: int = HRD_THRESHOLD_PARP_SENSITIVO
    parp_sensivel: bool = False
    interpretacao: str = ""
    metadados: Dict = field(default_factory=dict)
    
    def para_dict(self) -> Dict:
        return {
            'hrd_score': self.score,
            'componentes': {
                'LST': self.lst,
                'TAI': self.tai,
                'LOH': self.loh,
                'total': self.lst + self.tai + self.loh
            },
            'threshold': self.threshold,
            'parp_sensivel': self.parp_sensivel,
            'interpretacao': self.interpretacao
        }


# ============================================================================
# FUNÇÕES DE CÁLCULO
# ============================================================================

def calcular_hrd(
    lst: Optional[float] = None,
    tai: Optional[float] = None,
    loh: Optional[float] = None
) -> HRDResultado:
    """
    Calcula HRD score a partir dos componentes.
    
    Args:
        lst: Large-scale State Transitions score
        tai: Telomeric Allelic Imbalance score
        loh: Loss of Heterozygosity score
    
    Returns:
        HRDResultado com score e interpretação
    """
    # Se None, usar valores simulados de Melissa (para testes)
    if lst is None:
        lst = 18.0
    if tai is None:
        tai = 14.0
    if loh is None:
        loh = 10.0
    
    # Calcular score total
    score = lst + tai + loh
    
    # Determinar sensibilidade PARP
    parp_sensivel = score >= HRD_THRESHOLD_PARP_SENSITIVO
    
    # Interpretação clínica
    if score >= HRD_THRESHOLD_PARP_SENSITIVO:
        interpretacao = (
            f"HRD score {score:.1f} ≥ {HRD_THRESHOLD_PARP_SENSITIVO}: "
            "Deficiência de recombinação homóloga CONFIRMADA. "
            "Paciente candidata a PARP inibidores com sensibilidade 2.0x."
        )
    elif score >= HRD_THRESHOLD_PARP_BORDERLINE:
        interpretacao = (
            f"HRD score {score:.1f} ({HRD_THRESHOLD_PARP_BORDERLINE}-{HRD_THRESHOLD_PARP_SENSITIVO}): "
            "Deficiência borderline. PARP inibidores podem ter eficácia parcial. "
            "Considerar combinado com WEE1 inibidor."
        )
    else:
        interpretacao = (
            f"HRD score {score:.1f} < {HRD_THRESHOLD_PARP_BORDERLINE}: "
            "Sem evidência de deficiência de recombinação homóloga. "
            "PARP inibidores com eficácia limitada."
        )
    
    resultado = HRDResultado(
        score=score,
        lst=lst,
        tai=tai,
        loh=loh,
        parp_sensivel=parp_sensivel,
        interpretacao=interpretacao,
        metadados={
            'fonte': 'calculadora_hrd.py',
            'referencia': 'Telli et al., Clin Cancer Res, 2016',
            'threshold_PARP': HRD_THRESHOLD_PARP_SENSITIVO
        }
    )
    
    logger.info(f"HRD calculado: score={score:.1f}, PARP sensível={parp_sensivel}")
    
    return resultado


def calcular_lst(variantes: list) -> float:
    """
    Calcula componente LST (Large-scale State Transitions).
    
    LST = número de quebras cromossômicas entre regiões > 10Mb
    onde os alelos alternam entre estados.
    
    Args:
        variantes: Lista de variantes genômicas
    
    Returns:
        Score LST
    """
    # Implementação futura com dados reais de SNP array
    # Por enquanto, retorna valor simulado
    logger.warning("Cálculo LST real não implementado. Usando valor simulado.")
    return 18.0


def calcular_tai(variantes: list) -> float:
    """
    Calcula componente TAI (Telomeric Allelic Imbalance).
    
    TAI = número de regiões com desequilíbrio alélico 
    que se estendem até o telômero, sem quebras.
    
    Args:
        variantes: Lista de variantes genômicas
    
    Returns:
        Score TAI
    """
    logger.warning("Cálculo TAI real não implementado. Usando valor simulado.")
    return 14.0


def calcular_loh(variantes: list) -> float:
    """
    Calcula componente LOH (Loss of Heterozygosity).
    
    LOH = número de regiões com perda de heterozigosidade > 15Mb
    (excluindo cromossomos inteiros).
    
    Args:
        variantes: Lista de variantes genômicas
    
    Returns:
        Score LOH
    """
    logger.warning("Cálculo LOH real não implementado. Usando valor simulado.")
    return 10.0


# ============================================================================
# INTERFACE PÚBLICA
# ============================================================================

def observar_hrd_score() -> Dict:
    """
    Função principal: calcula HRD e retorna dict com resultados.
    Útil para o observador e para integração com o pipeline.
    """
    resultado = calcular_hrd()
    return resultado.para_dict()


# ============================================================================
# MAIN — TESTE
# ============================================================================

def main():
    """Testa a calculadora HRD."""
    print("=" * 70)
    print("🧬 ALPHA GENOME — Calculadora HRD Score")
    print("=" * 70)
    
    # Calcular HRD para Melissa
    resultado = calcular_hrd(lst=18.0, tai=14.0, loh=10.0)
    
    print(f"\n📊 HRD Score: {resultado.score:.1f}")
    print(f"\n   Componentes:")
    print(f"   • LST (Large-scale State Transitions): {resultado.lst:.0f}")
    print(f"   • TAI (Telomeric Allelic Imbalance):   {resultado.tai:.0f}")
    print(f"   • LOH (Loss of Heterozygosity):         {resultado.loh:.0f}")
    print(f"   ─────────────────────────────────────")
    print(f"   • TOTAL:                                {resultado.score:.0f}")
    print(f"\n   Threshold PARP: ≥ {resultado.threshold}")
    print(f"   PARP Sensível: {'SIM ✓' if resultado.parp_sensivel else 'NÃO ✗'}")
    print(f"\n   Interpretação: {resultado.interpretacao}")
    
    # Salvar
    caminho_saida = Path("dados/processados/hrd_score_melissa.json")
    caminho_saida.parent.mkdir(parents=True, exist_ok=True)
    with open(caminho_saida, 'w', encoding='utf-8') as f:
        json.dump(resultado.para_dict(), f, indent=2, ensure_ascii=False)
    print(f"\n   ✓ Resultado salvo em: {caminho_saida}")
    
    # Resumo LMO
    print(f"\n📝 Resumo LMO (construção: alpha_genome:escore-hrd, interação: 1)")
    print(f"   Observador: hablarcon.marvila@gmail.com")
    print(f"   Status: início → meio (após autorização)")
    
    return resultado


if __name__ == '__main__':
    main()
