"""
Alpha Fold 3 — Parser de Resultados de Docking Molecular
===========================================================
Léxico Modular de Observação (LMO)
Construção: alpha_fold_3:parser-resultados (Interação 1)

⭐ BIFURCAÇÃO: Laudo Dasa Genômica confirma BRCA1 POSITIVO + HRD POSITIVO
    → PARP inibidores (Olaparibe, Niraparibe) são PRIORIDADE #1 para docking
    → Adavosertibe (WEE1) é PRIORIDADE #2 para sinergia com PARP

Propósito:
    Parsear resultados de docking molecular do AlphaFold 3,
    extraindo afinidades (Kd, Ki, IC50) para parametrizar
    Morpheus e Vivarium.

Observador: hablarcon.marvila@gmail.com
"""

import json
import logging
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("alpha_fold_3.parser")


# ============================================================================
# MODELOS
# ============================================================================

@dataclass
class ParametroDrogaValidado:
    """
    Parâmetros de uma droga validados por docking molecular.
    
    Attributes:
        nome: Nome da droga
        alvo: Alvo molecular
        kd_um: Constante de dissociação (μM) — afinidade
        ki_um: Constante de inibição (μM)
        ic50_um: Concentração inibitória 50% (μM)
        t_half_h: Meia-vida (horas)
        clearance: Clearance (L/h)
        energia_ligacao_kcal_mol: Energia livre de ligação
        prioridade_docking: Prioridade definida pelo laudo genômico
        justificativa: Por que esta droga foi priorizada
    """
    nome: str
    alvo: str
    kd_um: float = 0.0
    ki_um: float = 0.0
    ic50_um: float = 0.0
    t_half_h: float = 0.0
    clearance: float = 0.0
    energia_ligacao_kcal_mol: float = 0.0
    prioridade_docking: int = 99
    justificativa: str = ""
    
    def para_dict(self) -> Dict:
        return asdict(self)
    
    def para_vivarium(self) -> Dict:
        """Converte para parâmetros do Vivarium."""
        return {
            'droga': self.nome,
            'kd_um': self.kd_um,
            'ic50_um': self.ic50_um,
            'eficiencia_bloqueio': self._calcular_eficiencia()
        }
    
    def para_morpheus(self) -> Dict:
        """Converte para parâmetros do Morpheus (se aplicável)."""
        return {
            'droga': self.nome,
            'ki_um': self.ki_um,
            't_half_h': self.t_half_h,
            'k_morte_caf': self._calcular_morte_caf()
        }
    
    def _calcular_eficiencia(self) -> float:
        """Calcula eficiência de bloqueio baseada em IC50."""
        if self.ic50_um <= 0.01:
            return 0.95  # Ultra-potente
        elif self.ic50_um <= 0.05:
            return 0.85  # Muito potente
        elif self.ic50_um <= 0.1:
            return 0.75  # Potente
        else:
            return 0.50  # Moderado
    
    def _calcular_morte_caf(self) -> float:
        """Calcula taxa de morte de CAFs baseada em Ki."""
        if self.ki_um <= 0.01:
            return 0.15  # Alta morte
        elif self.ki_um <= 0.05:
            return 0.10  # Média morte
        else:
            return 0.05  # Baixa morte


@dataclass
class ResultadosDocking:
    """
    Conjunto completo de resultados de docking para Melissa.
    
    ⭐ Prioridade definida pelo laudo Dasa Genômica:
        1. Olaparibe ↔ PARP1/BRCA1 (letalidade sintética)
        2. Niraparibe ↔ PARP1/2 (alternativa)
        3. Adavosertibe ↔ WEE1 (sinergia)
        4. Defantinibe ↔ FAK (preparação estromal)
        5. Avelumab ↔ PD-L1 (desmascaramento imune)
    """
    drogas: List[ParametroDrogaValidado] = field(default_factory=list)
    metadados: Dict = field(default_factory=dict)
    
    def adicionar(self, droga: ParametroDrogaValidado):
        self.drogas.append(droga)
    
    def get_por_nome(self, nome: str) -> Optional[ParametroDrogaValidado]:
        for d in self.drogas:
            if d.nome.lower() == nome.lower():
                return d
        return None
    
    def salvar_json(self, caminho: str = "dados/processados/resultados_docking_alphafold.json"):
        caminho = Path(caminho)
        caminho.parent.mkdir(parents=True, exist_ok=True)
        with open(caminho, 'w', encoding='utf-8') as f:
            json.dump(self.para_dict(), f, indent=2, ensure_ascii=False)
        logger.info(f"Resultados docking salvos em: {caminho}")
        return str(caminho)
    
    def para_dict(self) -> Dict:
        return {
            'drogas': [d.para_dict() for d in sorted(self.drogas, key=lambda x: x.prioridade_docking)],
            'metadados': self.metadados
        }


# ============================================================================
# DADOS DE DOCKING (SIMULADOS — BASEADOS EM LITERATURA)
# ============================================================================

def carregar_resultados_simulados() -> ResultadosDocking:
    """
    ⭐ Carrega resultados de docking baseados em dados da literatura.
    
    NOTA: Estes são valores simulados até o AlphaFold 3 real ser executado.
    Os valores são consistentes com a literatura para BRCA1+ HGSOC.
    
    Prioridades definidas pelo laudo Dasa Genômica:
    """
    resultados = ResultadosDocking()
    resultados.metadados = {
        'fonte': 'docking_simulado_literatura',
        'data': '2026-05-28',
        'laudo_referencia': 'Dasa Genômica — BRCA1 POSITIVO + HRD POSITIVO',
        'observador': 'hablarcon.marvila@gmail.com',
        'construcao_lmo': 'alpha_fold_3:parser-resultados',
        'interacao_lmo': 1,
        'bifurcacao': {
            'modelo_anterior': 'Foco Avelumab + Defantinibe (Fases 01-02)',
            'modelo_novo': '⭐ Foco Olaparibe + Niraparibe (Fase 03 validada)'
        }
    }
    
    # ⭐ PRIORIDADE #1: Olaparibe ↔ PARP1 (LETALIDADE SINTÉTICA)
    resultados.adicionar(ParametroDrogaValidado(
        nome="Olaparibe",
        alvo="PARP1",
        kd_um=0.0015,        # Ultra-alta afinidade (dados clínicos)
        ki_um=0.0010,
        ic50_um=0.0050,
        t_half_h=8.0,         # Meia-vida ~8h
        clearance=3.5,
        energia_ligacao_kcal_mol=-12.5,
        prioridade_docking=1,
        justificativa="BRCA1 POSITIVO + HRD POSITIVO → Letalidade sintética CONFIRMADA. Olaparibe é o PARP inibidor mais estudado em HGSOC BRCA+."
    ))
    
    # ⭐ PRIORIDADE #2: Niraparibe ↔ PARP1/2 (ALTERNATIVA)
    resultados.adicionar(ParametroDrogaValidado(
        nome="Niraparibe",
        alvo="PARP1/2",
        kd_um=0.0020,
        ki_um=0.0015,
        ic50_um=0.0038,
        t_half_h=36.0,        # Meia-vida longa (dose única diária)
        clearance=1.2,
        energia_ligacao_kcal_mol=-11.8,
        prioridade_docking=2,
        justificativa="Alternativa PARP com meia-vida de 36h. Vantagem logística (dose única diária). Boa penetração em tumor."
    ))
    
    # ⭐ PRIORIDADE #3: Adavosertibe ↔ WEE1 (SINERGIA TP53 MUTANTE)
    resultados.adicionar(ParametroDrogaValidado(
        nome="Adavosertibe (AZD1775)",
        alvo="WEE1",
        kd_um=0.012,
        ki_um=0.035,
        ic50_um=0.035,
        t_half_h=5.0,
        clearance=8.0,
        energia_ligacao_kcal_mol=-10.2,
        prioridade_docking=3,
        justificativa="Sinergia com PARP em TP53 mutante. WEE1 bloqueia checkpoint G2/M → catástrofe mitótica. Efeito PARP+WEE1 maximiza eliminação de CSCs."
    ))
    
    # 🥉 PRIORIDADE #4: Defantinibe ↔ FAK (PREPARAÇÃO ESTROMAL)
    resultados.adicionar(ParametroDrogaValidado(
        nome="Defantinibe (VS-6063)",
        alvo="FAK",
        kd_um=0.015,
        ki_um=0.015,
        ic50_um=0.025,
        t_half_h=12.0,
        clearance=6.0,
        energia_ligacao_kcal_mol=-9.5,
        prioridade_docking=4,
        justificativa="Fase 02: reduzir rigidez da matriz para melhor penetração do PARP inibidor na Fase 03."
    ))
    
    # 🥉 PRIORIDADE #5: Avelumab ↔ PD-L1 (DESMASCARAMENTO IMUNE)
    resultados.adicionar(ParametroDrogaValidado(
        nome="Avelumab",
        alvo="PD-L1",
        kd_um=0.002,
        ki_um=0.001,
        ic50_um=0.010,
        t_half_h=20.0,
        clearance=0.5,
        energia_ligacao_kcal_mol=-11.0,
        prioridade_docking=5,
        justificativa="Fase 01: desmascaramento imune. TP53 mutante → PD-L1=85%. Avelumab bloqueia checkpoint CD8."
    ))
    
    return resultados


# ============================================================================
# PARSER PARA JSON ALPHA FOLD 3 REAL
# ============================================================================

class ParserAlphaFold3:
    """Parser para resultados reais do AlphaFold 3 server."""
    
    def __init__(self, caminho_json: Optional[str] = None):
        self.caminho_json = caminho_json
    
    def parse(self) -> ResultadosDocking:
        """
        Parseia JSON do AlphaFold 3.
        
        Se não houver JSON real, retorna dados simulados baseados em literatura.
        """
        if self.caminho_json and Path(self.caminho_json).exists():
            return self._parse_json_real()
        else:
            logger.info("JSON AlphaFold 3 não encontrado. Usando dados simulados (literatura).")
            return carregar_resultados_simulados()
    
    def _parse_json_real(self) -> ResultadosDocking:
        """
        Parseia JSON real do AlphaFold 3.
        
        Estrutura esperada do JSON:
        {
            "drogas": [
                {
                    "nome": "Olaparibe",
                    "alvo": "PARP1",
                    "kd_um": 0.0015,
                    ...
                }
            ]
        }
        """
        with open(self.caminho_json, 'r') as f:
            dados = json.load(f)
        
        resultados = ResultadosDocking()
        
        for droga_data in dados.get('drogas', []):
            droga = ParametroDrogaValidado(
                nome=droga_data.get('nome', 'Desconhecido'),
                alvo=droga_data.get('alvo', 'Desconhecido'),
                kd_um=droga_data.get('kd_um', 0.0),
                ki_um=droga_data.get('ki_um', 0.0),
                ic50_um=droga_data.get('ic50_um', 0.0),
                t_half_h=droga_data.get('t_half_h', 0.0),
                clearance=droga_data.get('clearance', 0.0),
                energia_ligacao_kcal_mol=droga_data.get('energia_ligacao_kcal_mol', 0.0),
                prioridade_docking=droga_data.get('prioridade', 99),
                justificativa=droga_data.get('justificativa', '')
            )
            resultados.adicionar(droga)
        
        resultados.metadados = dados.get('metadados', {})
        logger.info(f"✅ Resultados AlphaFold 3 carregados de JSON real: {len(resultados.drogas)} drogas")
        
        return resultados


# ============================================================================
# INTERFACE PÚBLICA
# ============================================================================

def ler_resultados_alphafold(caminho_json: Optional[str] = None) -> ResultadosDocking:
    """
    Função principal: carrega resultados de docking.
    
    Args:
        caminho_json: Caminho para JSON do AlphaFold 3 ou None para dados simulados
    
    Returns:
        ResultadosDocking com todas as drogas
    """
    parser = ParserAlphaFold3(caminho_json)
    return parser.parse()


# ============================================================================
# MAIN — TESTE
# ============================================================================

def main():
    """Testa o parser AlphaFold 3 com os dados de Melissa."""
    print("=" * 80)
    print("🎯 ALPHA FOLD 3 — Parser de Resultados de Docking")
    print("=" * 80)
    
    # Carregar resultados
    resultados = ler_resultados_alphafold()
    
    print(f"\n📋 Droga(s) dockadas: {len(resultados.drogas)}")
    print(f"   Fonte: {resultados.metadados.get('fonte', 'desconhecida')}")
    
    print(f"\n{'#':<5} {'Droga':<30} {'Alvo':<20} {'Kd (μM)':<12} {'IC50 (μM)':<12} {'t½ (h)':<10}")
    print("-" * 90)
    for d in sorted(resultados.drogas, key=lambda x: x.prioridade_docking):
        print(f"{d.prioridade_docking:<5} {d.nome:<30} {d.alvo:<20} {d.kd_um:<12.4f} {d.ic50_um:<12.4f} {d.t_half_h:<10.1f}")
    
    print(f"\n📝 Justificativas:")
    for d in sorted(resultados.drogas, key=lambda x: x.prioridade_docking):
        print(f"  {d.prioridade_docking}. {d.nome}: {d.justificativa}")
    
    # Salvar JSON
    caminho = resultados.salvar_json()
    print(f"\n   ✓ Resultados salvos em: {caminho}")
    
    # Integração com Vivarium e Morpheus
    print(f"\n🔄 Integrando com Vivarium e Morpheus...")
    
    # Olaparibe → Vivarium (Fase 03)
    olaparibe = resultados.get_por_nome("Olaparibe")
    if olaparibe:
        params_vivarium = olaparibe.para_vivarium()
        print(f"   Olaparibe → Vivarium: eficiência bloqueio = {params_vivarium['eficiencia_bloqueio']*100:.0f}%")
    
    # Defantinibe → Morpheus (Fase 02)
    defantinibe = resultados.get_por_nome("Defantinibe (VS-6063)")
    if defantinibe:
        params_morpheus = defantinibe.para_morpheus()
        print(f"   Defantinibe → Morpheus: k_morte_caf = {params_morpheus['k_morte_caf']:2f}")
    
    print(f"\n📝 Resumo LMO (construção: alpha_fold_3:parser-resultados, interação: 1)")
    print(f"   Observador: hablarcon.marvila@gmail.com")
    print(f"   Bifurcação: Foco migrado de Avelumab/Defantinibe → Olaparibe/Niraparibe")
    print(f"   Status: início → meio (após autorização)")
    
    return resultados


if __name__ == '__main__':
    main()
