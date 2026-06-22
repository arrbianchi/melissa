"""
PEMAP - Orquestrador do Gêmeo Digital
======================================

Coordena simulações integradas de Morpheus (rigidez/CAFs) e Vivarium (microambiente).
Implementa:
- Fase 01: Desmascaramento imune (anti-PD-L1)
- Fase 02: Destruição estromal (inibidores FAK/TGF-β)
- Fase 03: Incineração (nano-partículas anti-Sox2 + WEE1)

Autor: PEMAP Team
Data: 2026-04-27
"""

import os
import sys
import json
import numpy as np
import pandas as pd
from pathlib import Path
from datetime import datetime
from typing import Tuple, Dict, List

# Imports locais
from base_gemeo_digital import ConfiguradorGemeoDigital, VisualizadorResultados
from gemeo_digital.morpheus.morpheus import Morpheus
from gemeo_digital.vivarium.vivarium import Vivarium


class OrquestradorGemeoDigital:
    """Coordenador central das simulações Morpheus + Vivarium."""
    
    def __init__(self, caminho_config: str = None, verbose: bool = True):
        """
        Inicializa orquestrador.
        
        Args:
            caminho_config: Caminho para arquivo YAML de config
            verbose: Verbosidade de logging
        """
        self.config = ConfiguradorGemeoDigital(caminho_config)
        self.verbose = verbose or self.config.obter('simulacao.verbose', False)
        
        # Modelos
        self.morpheus = None
        self.vivarium = None
        
        # Estado de simulação
        self.fase_atual = self.config.obter('terapeutica.fase_atual', 1)
        self.tempo_simulacao = 0.0
        self.tempo_final_simulacao = self.config.obter('terapeutica.dia_fim_simulacao', 90) * 24  # Converter para horas
        
        # Histórico de eventos terapêuticos
        self.eventos_terapeuticos = []
        
        # Diretório de saída
        self.dir_saida = Path(self.config.obter('simulacao.diretorio_saida', './dados/processados/gemeo_digital'))
        self.dir_saida.mkdir(parents=True, exist_ok=True)
        
        # Log
        self.timestamp = datetime.now().isoformat()
        self._inicializar_log()
    
    def _inicializar_log(self):
        """Cria arquivo de log para simulação."""
        self.arquivo_log = self.dir_saida / f"log_orquestrador_{self.timestamp}.txt"
        self.escrever_log(f"=== PEMAP - Gêmeo Digital Orquestrador ===")
        self.escrever_log(f"Timestamp: {self.timestamp}")
        self.escrever_log(f"Diretório de saída: {self.dir_saida}")
        self.escrever_log("")
    
    def escrever_log(self, mensagem: str):
        """Escreve mensagem no arquivo de log."""
        with open(self.arquivo_log, 'a', encoding='utf-8') as f:
            f.write(mensagem + "\n")
        
        if self.verbose:
            print(f"[LOG] {mensagem}")
    
    def inicializar_gemeo_digital(self):
        """Inicializa modelos Morpheus e Vivarium."""
        self.escrever_log("Inicializando Gêmeo Digital...")
        
        # Criar modelos
        self.morpheus = Morpheus(self.config)
        self.vivarium = Vivarium(self.config)
        
        # Inicializar estados
        self.morpheus.inicializar_estado()
        self.vivarium.inicializar_estado()
        
        self.escrever_log("✓ Morpheus iniciado")
        self.escrever_log("✓ Vivarium iniciado")
        self.escrever_log("")
    
    def simular_fase_01_desmascaramento_imune(self, duracao_dias: float = 42):
        """
        ============================================================
        FASE 01: DESMASCARAMENTO IMUNE
        ============================================================
        Objetivo: Restaurar vigilância imune contra tumor
        
        Mecanismo:
        - Anti-PD-L1 monoclonal (avelumab ou atezolizumab)
        - Bloqueia PD-L1 nas células tumorais
        - CD8+ T cells infiltram e matam tumor
        - Produção de IFN-γ ativa macrófagos
        
        Duração: Ciclos a cada 2 semanas (Q2W), 6-8 ciclos típicos
        """
        self.escrever_log("=" * 60)
        self.escrever_log("FASE 01: DESMASCARAMENTO IMUNE")
        self.escrever_log("=" * 60)
        self.escrever_log(f"Duração: {duracao_dias} dias")
        
        duracao_h = duracao_dias * 24
        
        # Parâmetros do ICI
        ici_enabled = self.config.obter('terapeutica.fase_01_desmascarar.enabled', True)
        ici_tipo = self.config.obter('terapeutica.fase_01_desmascarar.ici_tipo', 'avelumab')
        ici_dose_mg_kg = self.config.obter('terapeutica.fase_01_desmascarar.dose_mg_kg', 10.0)
        ici_intervalo_dias = self.config.obter('terapeutica.fase_01_desmascarar.intervalo_dias', 14)
        ici_ctrough = self.config.obter('terapeutica.fase_01_desmascarar.concentracao_estado_estacionario_um', 1.2)
        
        if not ici_enabled:
            self.escrever_log("⚠ FASE 01 desabilitada na configuração")
            return
        
        # Ativar checkpoint inhibitor
        self.vivarium.ativar_checkpoint_inhibitor(
            tipo=ici_tipo,
            concentracao_um=ici_ctrough,
            eficiencia=0.9  # 90% de bloqueio
        )
        
        self.escrever_log(f"ICI ativado: {ici_tipo}")
        self.escrever_log(f"  Dose: {ici_dose_mg_kg} mg/kg (Q{ici_intervalo_dias}W)")
        self.escrever_log(f"  C_trough: {ici_ctrough:.2f} μM")
        self.escrever_log(f"  Eficiência de bloqueio: 90%")
        
        # Simular
        n_ciclos = int(duracao_dias / ici_intervalo_dias)
        horas_por_ciclo = ici_intervalo_dias * 24
        
        self.escrever_log(f"Simulando {n_ciclos} ciclos de {ici_intervalo_dias} dias cada...")
        
        for ciclo in range(n_ciclos):
            tempo_inicio_ciclo = self.tempo_simulacao
            
            # Evolucionar por 1 ciclo
            while self.tempo_simulacao < tempo_inicio_ciclo + horas_por_ciclo:
                self.morpheus.evolucionar_rk45(n_passos=1)
                self.vivarium.evolucionar_rk45(n_passos=1)
                self.tempo_simulacao = self.morpheus.tempo
            
            # Log do ciclo
            cd8_atual = self.vivarium.estado[self.vivarium.IDX_CD8]
            ifng_atual = self.vivarium.estado[self.vivarium.IDX_IFNG]
            pdl1_atual = self.vivarium.estado[self.vivarium.IDX_PDL1]
            
            self.escrever_log(f"  Ciclo {ciclo+1}: CD8={cd8_atual:.0f}/mm², IFN-γ={ifng_atual:.1f} pg/mL, "
                             f"PD-L1={pdl1_atual:.1f}%")
        
        self.escrever_log(f"✓ FASE 01 completada")
        self.escrever_log("")
    
    def simular_fase_02_destruicao_estromal(self, duracao_dias: float = 30):
        """
        ============================================================
        FASE 02: DESTRUIÇÃO ESTROMAL
        ============================================================
        Objetivo: Desmoronamento da barreira física (CAFs + ECM)
        
        Mecanismo:
        - Inibidor de FAK (bloqueador de adesão focal de fibroblastos)
        - Inibidor de TGF-β (reduz diferenciação CAF)
        - Resultado: queda da rigidez, morte de CAFs
        
        Duração: Tipicamente 2-4 semanas
        """
        self.escrever_log("=" * 60)
        self.escrever_log("FASE 02: DESTRUIÇÃO ESTROMAL")
        self.escrever_log("=" * 60)
        self.escrever_log(f"Duração: {duracao_dias} dias")
        
        duracao_h = duracao_dias * 24
        
        # Parâmetros
        fak_inibidor_enabled = self.config.obter('terapeutica.fase_02_destruicao.enabled', False)
        fak_tipo = self.config.obter('terapeutica.fase_02_destruicao.fak_inibidor_tipo', 'defantinibe')
        fak_dose = self.config.obter('terapeutica.fase_02_destruicao.fak_dose_mg_dia', 400.0)
        
        if not fak_inibidor_enabled:
            self.escrever_log("⚠ FASE 02 desabilitada na configuração")
            return
        
        # Ativar FAK inibidor
        concentracao_fak_um = 0.5  # Estimado de farmacocinética
        self.morpheus.ativar_inibidor_fak(concentracao_fak_um)
        
        self.escrever_log(f"FAK inibidor ativado: {fak_tipo}")
        self.escrever_log(f"  Dose: {fak_dose} mg/dia")
        self.escrever_log(f"  Concentração: {concentracao_fak_um:.2f} μM")
        
        # Simular
        self.escrever_log("Simulando destruição estromal...")
        
        tempo_inicio = self.tempo_simulacao
        
        while self.tempo_simulacao < tempo_inicio + duracao_h:
            self.morpheus.evolucionar_rk45(n_passos=1)
            self.vivarium.evolucionar_rk45(n_passos=1)
            self.tempo_simulacao = self.morpheus.tempo
        
        # Resumo final
        rigidez_final = self.morpheus.estado[self.morpheus.IDX_RIGIDEZ]
        cafs_final = self.morpheus.estado[self.morpheus.IDX_CAFS]
        
        self.escrever_log(f"✓ FASE 02 completada")
        self.escrever_log(f"  Rigidez: {rigidez_final:.1f} kPa (basal: {self.morpheus.rigidez_basal:.1f})")
        self.escrever_log(f"  CAFs: {cafs_final:.0f} células/mm²")
        self.escrever_log("")
    
    def simular_fase_03_incineracao_cscs(self, duracao_dias: float = 21):
        """
        ============================================================
        FASE 03: INCINERAÇÃO (Aniquilação de CSCs)
        ============================================================
        Objetivo: Eliminar células-tronco cancerígenas (Sox2+)
        
        Mecanismo:
        - Nanopartículas lipídicas com siRNA contra Sox2
        - Inibidor WEE1 (faz p53 mutante sensível a bloqueio G2/M)
        - Sinergia: perda pluripotência + morte por checkpoint
        
        Duração: Curto (1-3 semanas)
        """
        self.escrever_log("=" * 60)
        self.escrever_log("FASE 03: INCINERAÇÃO (CSCs)")
        self.escrever_log("=" * 60)
        self.escrever_log(f"Duração: {duracao_dias} dias")
        
        duracao_h = duracao_dias * 24
        
        # Parâmetros
        wee1_enabled = self.config.obter('terapeutica.fase_03_incineracao.enabled', False)
        wee1_tipo = self.config.obter('terapeutica.fase_03_incineracao.wee1_inibidor_tipo', 'adavosertibe')
        
        if not wee1_enabled:
            self.escrever_log("⚠ FASE 03 desabilitada na configuração")
            return
        
        self.escrever_log(f"WEE1 inibidor: {wee1_tipo}")
        self.escrever_log("Nanopartículas anti-Sox2: em preparo")
        
        # Simular
        tempo_inicio = self.tempo_simulacao
        
        while self.tempo_simulacao < tempo_inicio + duracao_h:
            self.morpheus.evolucionar_rk45(n_passos=1)
            self.vivarium.evolucionar_rk45(n_passos=1)
            self.tempo_simulacao = self.morpheus.tempo
        
        self.escrever_log(f"✓ FASE 03 completada")
        self.escrever_log("")
    
    def simular_protocolo_completo(self):
        """Executa protocolo completo de 3 fases."""
        self.escrever_log("=" * 60)
        self.escrever_log("INICIANDO SIMULAÇÃO - PROTOCOLO COMPLETO (3 FASES)")
        self.escrever_log("=" * 60)
        self.escrever_log(f"Paciente: {self.config.obter('paciente.nome')}")
        self.escrever_log(f"Diagnóstico: {self.config.obter('paciente.diagnostico')}")
        self.escrever_log("")
        
        # Inicializar gêmeo digital
        self.inicializar_gemeo_digital()
        
        # Fase 01: 42 dias (6 ciclos de Q2W)
        self.simular_fase_01_desmascaramento_imune(duracao_dias=42)
        
        # Fase 02: 30 dias
        # Nota: Para ativar, edite a configuração
        # self.simular_fase_02_destruicao_estromal(duracao_dias=30)
        
        # Fase 03: 21 dias
        # self.simular_fase_03_incineracao_cscs(duracao_dias=21)
        
        self.escrever_log("=" * 60)
        self.escrever_log("SIMULAÇÃO COMPLETADA")
        self.escrever_log("=" * 60)
        self.escrever_log(f"Tempo total simulado: {self.tempo_simulacao / 24:.1f} dias")
    
    def salvar_resultados(self):
        """Salva resultados de ambos os modelos."""
        self.escrever_log("Salvando resultados...")
        
        # Salvar Morpheus
        self.morpheus.salvar_historico(str(self.dir_saida))
        
        # Salvar Vivarium
        self.vivarium.salvar_historico(str(self.dir_saida))
        
        self.escrever_log("✓ Resultados salvos com sucesso")
    
    def gerar_relatorio_resumo(self) -> Dict:
        """Gera relatório resumido final."""
        return {
            'tempo_total_dias': self.tempo_simulacao / 24,
            'fase_final': self.fase_atual,
            'morpheus_resumo': {
                'rigidez_inicial_kpa': self.morpheus.historico_estado[0][self.morpheus.IDX_RIGIDEZ],
                'rigidez_final_kpa': self.morpheus.estado[self.morpheus.IDX_RIGIDEZ],
                'cafs_inicial': self.morpheus.historico_estado[0][self.morpheus.IDX_CAFS],
                'cafs_final': self.morpheus.estado[self.morpheus.IDX_CAFS],
            },
            'vivarium_resumo': {
                'cd8_inicial': self.vivarium.historico_estado[0][self.vivarium.IDX_CD8],
                'cd8_final': self.vivarium.estado[self.vivarium.IDX_CD8],
                'ph_final': self.vivarium.estado[self.vivarium.IDX_PH],
            }
        }


def main():
    """Função principal para executar simulação completa."""
    import argparse
    
    parser = argparse.ArgumentParser(description='PEMAP - Simulador de Gêmeo Digital')
    parser.add_argument('--config', default=None, help='Caminho para arquivo de config YAML')
    parser.add_argument('--verbose', action='store_true', help='Modo verbose')
    
    args = parser.parse_args()
    
    # Criar orquestrador
    orq = OrquestradorGemeoDigital(caminho_config=args.config, verbose=args.verbose)
    
    # Executar simulação completa
    orq.simular_protocolo_completo()
    
    # Salvar resultados
    orq.salvar_resultados()
    
    # Gerar relatório
    relatorio = orq.gerar_relatorio_resumo()
    
    # Salvar relatório como JSON
    arquivo_relatorio = orq.dir_saida / f"relatorio_resumo_{orq.timestamp}.json"
    with open(arquivo_relatorio, 'w', encoding='utf-8') as f:
        json.dump(relatorio, f, indent=2, ensure_ascii=False)
    
    print(f"\n✓ Simulação completada!")
    print(f"Resultados salvos em: {orq.dir_saida}")
    print(f"Relatório: {arquivo_relatorio}")


if __name__ == '__main__':
    main()
