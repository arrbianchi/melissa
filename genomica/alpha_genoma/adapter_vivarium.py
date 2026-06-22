"""
Alpha Genome → Vivarium — Adapter de Integração
================================================
Léxico Modular de Observação (LMO)
Construção: alpha_genome:leitura-vcf (Interação 1)

⚠️ INTERAÇÃO 1 — BIFURCAÇÃO: NOVOS PARÂMETROS COM LAUDO REAL
====================================================================
Com BRCA1 POSITIVO + HRD POSITIVO:
    - PD-L1: 85% (TP53 mutante — inalterado)
    - PARP sensibilidade: 4.0x (↑↑ de 2.0x anterior)
        BRCA1 mutante → 2.0x (abolição HR)
        HRD positivo  → 2.0x (deficiência confirmada)
        Efeito COMPOSTO → 4.0x
    - Fase 03: PRIORITÁRIA — PARP inibidor como primeira linha após Fase 02
====================================================================

Propósito:
    Converte o GenotipoMelissa (saída do leitor VCF) em parâmetros
    de calibração para o modelo Vivarium.

Correlação biológica:
    - TP53 mutante → PD-L1 ↑ (escape imune via checkpoint)
    - TP53 wildtype → PD-L1 normal (~5%)
    - BRCA1 mutante → abolição completa de HR → PARP ultra-sensível
    - HRD positivo → confirma deficiência de reparo → PARP sensível
    - BRCA1 + HRD = EFEITO COMBINADO → PARP sensibilidade 4.0x

Observador: hablarcon.marvila@gmail.com
"""

import logging
from typing import Dict, Any
from pathlib import Path
import sys

# Adicionar caminho para importar módulos do projeto
sys.path.insert(0, str(Path(__file__).parent.parent.parent / 'simulacao'))

# Importar genótipo
from genomica.alpha_genoma.leitor_vcf import GenotipoMelissa

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("alpha_genome.adapter_vivarium")


class ParametrosVivarium:
    """
    Parâmetros calibrados para o Vivarium baseados no genótipo.
    
    Attributes:
        pdl1_percentual: % de células PD-L1+ (85% para TP53 mutante)
        parp_sensibilidade: Multiplicador de sensibilidade a PARP 
            (1.0x normal, 2.0x HRD+, 4.0x BRCA1+HRD+)
        parp_multiplicador_fase03: Fator de morte tumoral por PARP
        tp53_status: Status da mutação TP53
        hrd_score: Escore HRD
        parp_candidato: Elegível para PARP inibidor?
    """
    
    def __init__(self):
        self.pdl1_percentual: float = 5.0       # % de células PD-L1+
        self.parp_sensibilidade: float = 1.0     # Multiplicador PARP
        self.parp_multiplicador_fase03: float = 0.0  # Fator de morte PARP
        self.tp53_status: str = "wildtype"
        self.hrd_score: float = 0.0
        self.parp_candidato: bool = False        # Candidato a PARP inibidor?
        self.notas_calibracao: list = []
    
    def para_dict(self) -> Dict:
        """Converte para dict para logging/config."""
        return {
            'pdl1_percentual': self.pdl1_percentual,
            'parp_sensibilidade': self.parp_sensibilidade,
            'parp_multiplicador_fase03': self.parp_multiplicador_fase03,
            'tp53_status': self.tp53_status,
            'hrd_score': self.hrd_score,
            'parp_candidato': self.parp_candidato,
            'notas_calibracao': self.notas_calibracao
        }


def calibrar_vivarium(genoma: GenotipoMelissa) -> ParametrosVivarium:
    """
    ⭐ Calibra parâmetros do Vivarium com base no genótipo REAL de Melissa.
    
    Bifurcação (Interação 1):
    - BRCA1 POSITIVO + HRD POSITIVO = PARP sensibilidade 4.0x (↑↑)
    
    Args:
        genoma: GenotipoMelissa do leitor VCF (dados reais do laudo)
    
    Returns:
        ParametrosVivarium com valores calibrados
    """
    params = ParametrosVivarium()
    params.tp53_status = genoma.tp53_status
    params.hrd_score = genoma.hrd_score
    
    # ========================================================================
    # 1. TP53 → PD-L1 (inalterado)
    # ========================================================================
    if genoma.tp53_status == "mutante_bialélico":
        params.pdl1_percentual = 85.0
        params.notas_calibracao.append(
            f"TP53 {genoma.tp53_mutacao} (bialélico) → PD-L1 = 85%"
        )
    else:
        params.pdl1_percentual = 5.0
    
    # ========================================================================
    # 2. ⭐ BIFURCAÇÃO: BRCA1 + HRD → PARP sensibilidade 4.0x
    # ========================================================================
    # Lógica de decisão:
    #   BRCA1 mutante   → abolição completa de HR → +2.0x
    #   HRD positivo     → confirma deficiência    → +2.0x
    #   BRCA1 + HRD      → efeito COMPOSTO         → 4.0x (NÃO ADITIVO, SINÉRGICO)
    #
    # Para BRCA2 mutante isolado → 2.0x
    # Para HRD positivo isolado  → 2.0x
    
    brca_mutante = genoma.brca1_status == "mutante" or genoma.brca2_status == "mutante"
    hrd_positivo = genoma.hrd_positivo
    
    if brca_mutante and hrd_positivo:
        # ⭐ CENÁRIO REAL DE MELISSA: BRCA1 POSITIVO + HRD POSITIVO
        params.parp_sensibilidade = 4.0
        params.parp_multiplicador_fase03 = 4.0
        params.parp_candidato = True
        params.notas_calibracao.append(
            f"🚨 CENÁRIO BRCA1+HRD+: BRCA1 mutante + HRD POSITIVO (score {genoma.hrd_score}) → "
            f"PARP sensibilidade 4.0x (efeito combinado). "
            f"Fase 03 VALIDADA como PRIORITÁRIA."
        )
    elif brca_mutante:
        params.parp_sensibilidade = 2.0
        params.parp_multiplicador_fase03 = 2.0
        params.parp_candidato = True
        params.notas_calibracao.append(
            f"BRCA mutante isolado → PARP sensibilidade 2.0x"
        )
    elif hrd_positivo:
        params.parp_sensibilidade = 2.0
        params.parp_multiplicador_fase03 = 2.0
        params.parp_candidato = True
        params.notas_calibracao.append(
            f"HRD POSITIVO isolado → PARP sensibilidade 2.0x"
        )
    else:
        params.parp_sensibilidade = 1.0
        params.parp_multiplicador_fase03 = 1.0
        params.parp_candidato = False
        params.notas_calibracao.append(
            f"BRCA WT + HRD negativo → PARP sensibilidade normal (1.0x)"
        )
    
    logger.info(f"Vivarium calibrado com genótipo REAL: PD-L1={params.pdl1_percentual}%, "
                f"PARP sens={params.parp_sensibilidade}x, "
                f"Fase 03={'ATIVADA' if params.parp_candidato else 'desabilitada'}")
    
    return params


def aplicar_ao_vivarium(vivarium, genoma: GenotipoMelissa):
    """
    Aplica calibração genômica diretamente ao objeto Vivarium.
    
    Args:
        vivarium: Instância de Vivarium (de simulacao/gemeo_digital/vivarium/)
        genoma: GenotipoMelissa
    """
    params = calibrar_vivarium(genoma)
    
    # Aplicar PD-L1
    vivarium.estado[vivarium.IDX_PDL1] = params.pdl1_percentual
    vivarium.pdl1_percentual_override = params.pdl1_percentual
    
    # Aplicar sensibilidade PARP (para Fase 03)
    vivarium.parp_sensibilidade = params.parp_sensibilidade
    vivarium.parp_multiplicador_fase03 = params.parp_multiplicador_fase03
    
    # Logging
    for nota in params.notas_calibracao:
        logger.info(f"  → {nota}")
    
    logger.info(f"✓ Vivarium calibrado com sucesso via adapter genômico")
    
    return params


# ============================================================================
# MAIN — TESTE
# ============================================================================

def main():
    """Testa o adapter com dados REAIS de Melissa."""
    print("=" * 80)
    print("🧬 ALPHA GENOME → VIVARIUM — Adapter (Dados Reais)")
    print("=" * 80)
    
    # 1. ⭐ Carregar genótipo REAL
    from genomica.alpha_genoma.leitor_vcf import ler_vcf
    genoma = ler_vcf(usar_dados_reais=True)
    
    print(f"\n📋 GENÓTIPO REAL CARREGADO:")
    print(f"   TP53: {genoma.tp53_mutacao} ({genoma.tp53_status})")
    print(f"   BRCA1: {genoma.brca1_status} ← POSITIVO")
    print(f"   HRD: POSITIVO (score {genoma.hrd_score}) ← POSITIVO")
    
    # 2. Calibrar Vivarium
    print(f"\n📊 CALIBRANDO VIVARIUM COM DADOS REAIS...")
    params = calibrar_vivarium(genoma)
    
    # 3. Exibir parâmetros calibrados
    print(f"\n📈 PARÂMETROS RESULTANTES:")
    print(f"   PD-L1: {params.pdl1_percentual}%")
    print(f"   PARP sensibilidade: {params.parp_sensibilidade}x ⭐ (↑↑ de 2.0x anterior)")
    print(f"   PARP candidato: {'SIM — PRIORITÁRIO' if params.parp_candidato else 'NÃO'}")
    print(f"   Fase 03: {'VALIDADA — ATIVAR IMEDIATAMENTE' if params.parp_candidato else 'AGUARDANDO'}")
    
    print(f"\n📝 Notas de calibração:")
    for nota in params.notas_calibracao:
        print(f"   • {nota}")
    
    print(f"\n📝 Resumo LMO (construção: alpha_genome:leitura-vcf, interação: 1)")
    print(f"   Observador: hablarcon.marvila@gmail.com")
    print(f"   Bifurcação: BRCA1 WT → BRCA1 POSITIVO | HRD 42.5 → HRD +12.0")
    print(f"   Impacto: PARP sens 2.0x → 4.0x | Fase 03 desabilitada → VALIDADA")
    
    return params


if __name__ == '__main__':
    main()
