"""
PEMAP - Vivarium: Simulação do Microambiente Tumoral
=====================================================

Vivarium modela a evolução do microambiente tumoral, incluindo:
- Fluxo metabólico (glicose, glutamina, citocinas)
- Acidificação pH
- Evasão imune (PD-L1, CD8+ T cells, Tregs)
- Resposta a checkpoint inhibitors (anti-PD-L1)

Variáveis de estado:
  y[0]: Concentração de glicose (mM)
  y[1]: Concentração de glutamina (mM)
  y[2]: Concentração de lactato (mM) - causa acidificação
  y[3]: Concentração de amônia (mM) - imunossupressor
  y[4]: pH do microambiente (7.4 = normal)
  y[5]: Expressão PD-L1 (% de células)
  y[6]: Densidade de CD8+ T cells (células/mm²)
  y[7]: Densidade de Tregs (células/mm²)
  y[8]: Citocina IL-10 (pg/mL) - imunossupressor
  y[9]: Fator TGF-β (pg/mL) - imunossupressor
  y[10]: Concentração de IFN-γ (pg/mL) - pró-inflamação
  y[11]: Massa tumoral (unidades relativas)

Dinâmica:
- Tumor consome glicose e glutamina (Warburg)
- Produção de lactato e amônia (imunossupressão)
- Acidificação reduz infiltração de CD8 e ativa Tregs
- PD-L1 bloqueia CD8 (checkpoint)
- Checkpoint inhibitors (anti-PD-L1) restauram função CD8
- CD8 matam células tumorais

Autor: PEMAP Team
Data: 2026-04-27
"""

import numpy as np
from base_gemeo_digital import OsciladorBiologicoBase, ConfiguradorGemeoDigital


class Vivarium(OsciladorBiologicoBase):
    """Simulador do microambiente tumoral."""
    
    # Índices de estado
    IDX_GLICOSE = 0
    IDX_GLUTAMINA = 1
    IDX_LACTATO = 2
    IDX_AMONIA = 3
    IDX_PH = 4
    IDX_PDL1 = 5
    IDX_CD8 = 6
    IDX_TREGS = 7
    IDX_IL10 = 8
    IDX_TGFB = 9
    IDX_IFNG = 10
    IDX_MASSA_TUMORAL = 11
    NUM_ESTADOS = 12
    
    def __init__(self, config: ConfiguradorGemeoDigital, condicoes_iniciais: dict | None = None):
        """Inicializa modelo Vivarium.
        
        Args:
            config: Objeto ConfiguradorGemeoDigital
            condicoes_iniciais: Override de condições iniciais (opcional)
        """
        super().__init__(config, nome_modelo='Vivarium')
        self._condicoes_iniciais = condicoes_iniciais
        
        # Parâmetros de metabolismo
        self.glicose_basal_normal = config.obter('vivarium.metabolismo.glicose_basal_mm', 5.0)
        self.glutamina_basal_normal = config.obter('vivarium.metabolismo.glutamina_basal_mm', 0.6)
        
        # Constantes cinéticas
        self.k_consumo_glicose = 0.2    # mM/h
        self.k_producao_lactato = 0.3   # Por glicose consumida
        self.k_consumo_glutamina = 0.15
        self.k_producao_amonia = 0.08   # Por glutamina
        
        # Dinâmica de pH
        self.ph_basal = 7.4
        self.k_acidificacao_por_lactato = 0.01  # ΔpH_dt ∝ [Lactato]
        self.k_buffer_ph = 0.05          # Taxa de buffering
        
        # Imunologia
        self.k_infiltracao_cd8_basal = 0.01      # Infiltração basal
        self.k_morte_cd8_por_pdl1 = 0.05         # Taxa de morte por PD-L1
        self.k_morte_cd8_por_acidose = 0.02      # Taxa de morte por pH baixo
        self.k_proliferacao_cd8_estimulado = 0.1  # Com coestimulação
        
        self.k_infiltracao_tregs_basal = 0.005
        self.k_proliferacao_tregs_por_tgfb = 0.01
        self.k_morte_tregs_basal = 0.002
        
        # Citocinas
        self.k_producao_il10_basal = 1.0
        self.k_producao_tgfb_basal = 2.0
        self.k_clearance_citocinas = 0.01
        
        # Checkpoint inhibitor (anti-PD-L1)
        self.ici_ativo = False
        self.ici_tipo = None
        self.concentracao_ici_um = 0.0
        self.eficiencia_bloqueio_pdl1 = 0.0  # 0-1
        
        # Dados de simulação da morte tumoral por CD8
        self.cd8_mata_tumor = False  # Ativa citotoxicidade
        self.taxa_morte_tumoral_base = 0.0  # Será atualizado por CD8
        
        # Terapias de letalidade sintética (Fase 03)
        self.parp_ativo = False
        self.parp_concentracao = 0.0
        self.parp_sensibilidade = 1.0
        self.k_morte_parp = 0.15
        
        self.wee1_ativo = False
        self.wee1_concentracao = 0.0
        self.wee1_eficiencia = 0.0
        
        self.sox2_ativo = False
        self.sox2_eficiencia = 0.0
        
        # Parâmetros de massa tumoral
        self.k_crescimento_tumor = 0.003
        self.k_morte_tumor_basal = 0.001
        self.k_morte_tumor_cd8 = 0.001  # Morte por CD8 ativado
    
    def inicializar_estado(self):
        """Inicializa vetor de estado."""
        self.estado = np.zeros(self.NUM_ESTADOS)
        
        ci = self._condicoes_iniciais or {}
        
        # Metabolismo - microambiente tumoral (depleto de glicose, glutamina acumulada)
        self.estado[self.IDX_GLICOSE] = ci.get('glicose', 0.5)
        self.estado[self.IDX_GLUTAMINA] = ci.get('glutamina', 0.1)
        self.estado[self.IDX_LACTATO] = ci.get('lactato', 8.0)
        self.estado[self.IDX_AMONIA] = ci.get('amonia', 1.5)
        
        # pH acidótico no microambiente tumoral
        self.estado[self.IDX_PH] = ci.get('ph', 6.5)
        
        # PD-L1 forte em HGSOC
        self.estado[self.IDX_PDL1] = ci.get('pdl1', 85.0)
        
        # Infiltração imediato reduzida (tumoral)
        self.estado[self.IDX_CD8] = ci.get('cd8', 30.0)
        self.estado[self.IDX_TREGS] = ci.get('tregs', 80.0)
        
        # Citocinas imunossupressoras
        self.estado[self.IDX_IL10] = ci.get('il10', 45.0)
        self.estado[self.IDX_TGFB] = ci.get('tgfb', 150.0)
        self.estado[self.IDX_IFNG] = ci.get('ifng', 5.0)
        
        # Massa tumoral inicial
        self.estado[self.IDX_MASSA_TUMORAL] = ci.get('massa_tumoral', 100.0)
        
        if self.verbose:
            print(f"[{self.nome_modelo}] Estado inicial do microambiente tumoral:")
            print(f"  Glicose: {self.estado[self.IDX_GLICOSE]:.2f} mM (normal ~5 mM)")
            print(f"  Glutamina: {self.estado[self.IDX_GLUTAMINA]:.2f} mM")
            print(f"  Lactato: {self.estado[self.IDX_LACTATO]:.2f} mM (acidificação)")
            print(f"  pH: {self.estado[self.IDX_PH]:.2f} (normal 7.4)")
            print(f"  PD-L1: {self.estado[self.IDX_PDL1]:.1f}% (immunoevasão)")
            print(f"  CD8+ T: {self.estado[self.IDX_CD8]:.0f} células/mm² (infiltração)")
            print(f"  Tregs: {self.estado[self.IDX_TREGS]:.0f} células/mm²")
    
    def calcular_derivadas(self, estado: np.ndarray, tempo: float) -> np.ndarray:
        """
        Calcula dy/dt para dinâmica do microambiente.
        
        Lógica:
        1. Metabolismo: tumor consome glicose/glutamina, produz lactato/amônia
        2. Acidificação: lactato reduz pH
        3. Imunologia: CD8 infiltram, sofrem apoptose por PD-L1/acidose
        4. Tregs: proliferam com TGF-β, imunossuprimem
        5. Checkpoint inhibitor: bloqueia PD-L1, restaura CD8
        """
        dy = np.zeros_like(estado)
        
        # Extrair variáveis
        glicose = estado[self.IDX_GLICOSE]
        glutamina = estado[self.IDX_GLUTAMINA]
        lactato = estado[self.IDX_LACTATO]
        amonia = estado[self.IDX_AMONIA]
        ph = estado[self.IDX_PH]
        pdl1 = estado[self.IDX_PDL1]
        cd8 = estado[self.IDX_CD8]
        tregs = estado[self.IDX_TREGS]
        il10 = estado[self.IDX_IL10]
        tgfb = estado[self.IDX_TGFB]
        ifng = estado[self.IDX_IFNG]
        
        # ====================================================================
        # 1. METABOLISMO - GLICOSE E GLUTAMINA
        # ====================================================================
        
        # Consumo de glicose por tumor (Warburg: glicolisis anaeróbia)
        consumo_glicose = self.k_consumo_glicose * (glicose / (0.5 + glicose))  # Saturação
        dy[self.IDX_GLICOSE] = -consumo_glicose
        
        # Produção de lactato (2 lactato por glicose)
        producao_lactato = self.k_producao_lactato * consumo_glicose
        clearance_lactato = 0.01 * lactato  # Clearance basal
        dy[self.IDX_LACTATO] = producao_lactato - clearance_lactato
        
        # Glutamina (durante glutaminólise)
        consumo_glutamina = self.k_consumo_glutamina * (glutamina / (0.1 + glutamina))
        dy[self.IDX_GLUTAMINA] = -consumo_glutamina
        
        # Amônia (produto de glutaminólise)
        producao_amonia = self.k_producao_amonia * consumo_glutamina
        clearance_amonia = 0.02 * amonia  # Hepatic clearance (simulado)
        dy[self.IDX_AMONIA] = producao_amonia - clearance_amonia
        
        # ====================================================================
        # 2. DINÂMICA DE pH (Acidificação por lactato)
        # ====================================================================
        # pH diminui com lactato: Henderson-Hasselbalch simplificado
        # dpH/dt ∝ -(pK_lactato - pH) * [lactato]
        
        acidificacao = self.k_acidificacao_por_lactato * lactato  # pH diminui
        buffering = self.k_buffer_ph * (self.ph_basal - ph)  # Restaura pH basal
        dy[self.IDX_PH] = -acidificacao + buffering
        dy[self.IDX_PH] = np.clip(dy[self.IDX_PH], -0.1, 0.1)  # Limitar taxa
        
        # ====================================================================
        # 3. DINÂMICA DE PD-L1
        # ====================================================================
        # PD-L1 é constante em HGSOC (mutação, falta de p53)
        # Mas checkpoint inhibitor (anti-PD-L1) pode bloqueá-lo funcionalmente
        
        # Se anti-PD-L1 ativo, reduz eficácia de PD-L1 (não remove, apenas bloqueia)
        pdl1_bloqueada = pdl1 * (1.0 - self.eficiencia_bloqueio_pdl1)
        dy[self.IDX_PDL1] = 0.0  # PD-L1 estável (não muda expressão)
        
        # ====================================================================
        # 4. DINÂMICA DE CD8+ T CELL
        # ====================================================================
        # CD8 infiltram, sofrem apoptose por PD-L1 e acidose
        
        # Infiltração CD8 basal (ativação por outros sinais)
        infiltracao_cd8 = self.k_infiltracao_cd8_basal * (cd8 / (1.0 + cd8))
        
        # Apoptose CD8 por PD-L1 (proporcional a PD-L1 não bloqueada)
        apoptose_pdl1 = self.k_morte_cd8_por_pdl1 * cd8 * (pdl1_bloqueada / 100.0)
        
        # Apoptose CD8 por acidose (pH baixo)
        acidose_relativa = max(0, self.ph_basal - ph)  # 0 em pH normal
        apoptose_acidose = self.k_morte_cd8_por_acidose * cd8 * acidose_relativa
        
        # Apoptose basal
        morte_cd8_basal = 0.001 * cd8
        
        # Se checkpoint inhibitor ativo e PD-L1 bloqueada: CD8 recebem coestimulação
        proliferacao_cd8_coestimulado = 0.0
        if self.ici_ativo and pdl1_bloqueada < 20.0:  # Se bloqueio eficiente
            proliferacao_cd8_coestimulado = self.k_proliferacao_cd8_estimulado * cd8
        
        dy[self.IDX_CD8] = infiltracao_cd8 - apoptose_pdl1 - apoptose_acidose - morte_cd8_basal \
                          + proliferacao_cd8_coestimulado
        dy[self.IDX_CD8] = np.clip(dy[self.IDX_CD8], -cd8*0.3, cd8*0.5)  # Limitar
        
        # ====================================================================
        # 5. DINÂMICA DE TREGS (Regulatórias)
        # ====================================================================
        # Tregs proliferam em microambiente acidótico com TGF-β
        
        # Infiltração Treg basal
        infiltracao_tregs = self.k_infiltracao_tregs_basal * (tregs / (1.0 + tregs))
        
        # Proliferação por TGF-β (importante nas Tregs)
        proliferacao_tregs = self.k_proliferacao_tregs_por_tgfb * tregs * (tgfb / 100.0)
        
        # Morte Treg basal (baixa)
        morte_tregs = self.k_morte_tregs_basal * tregs
        
        # Se CD8 alto (após checkpoint inhibitor), Tregs podem ser eliminadas
        supressao_tregs_por_cd8 = 0.01 * tregs * (cd8 / 100.0)
        
        dy[self.IDX_TREGS] = infiltracao_tregs + proliferacao_tregs - morte_tregs - \
                            supressao_tregs_por_cd8
        dy[self.IDX_TREGS] = np.clip(dy[self.IDX_TREGS], -tregs*0.2, tregs*0.3)
        
        # ====================================================================
        # 6. CITOCINAS IMUNOSSUPRESSORAS
        # ====================================================================
        
        # IL-10 (produzida por Tregs, macrófagos, células tumorais)
        producao_il10 = self.k_producao_il10_basal + 0.5 * (tregs / 100.0)
        clearance_il10 = self.k_clearance_citocinas * il10
        dy[self.IDX_IL10] = producao_il10 - clearance_il10
        
        # TGF-β (produzida por CAFs, Tregs, tumor)
        producao_tgfb = self.k_producao_tgfb_basal + 0.1 * tregs
        clearance_tgfb = self.k_clearance_citocinas * tgfb
        dy[self.IDX_TGFB] = producao_tgfb - clearance_tgfb
        
        # IFN-γ (produzido por CD8 ativados)
        producao_ifng_por_cd8 = 0.05 * cd8 * (1.0 - pdl1_bloqueada / 100.0)  # Bloqueio reduz
        clearance_ifng = 0.02 * ifng  # Clearance mais rápido
        dy[self.IDX_IFNG] = producao_ifng_por_cd8 - clearance_ifng
        
        # ====================================================================
        # 7. MASSA TUMORAL
        # ====================================================================
        # Crescimento depende de glicose disponível e pH (acidose favorece invasão)
        massa = estado[self.IDX_MASSA_TUMORAL]
        fator_nutriente = glicose / (0.5 + glicose)  # Saturação por glicose
        crescimento = self.k_crescimento_tumor * massa * fator_nutriente
        
        # Morte basal
        morte_basal = self.k_morte_tumor_basal * massa
        
        # Morte por CD8 (citotoxicidade imune)
        morte_cd8 = self.k_morte_tumor_cd8 * cd8 * massa / 100.0
        
        # Morte por PARP inibidor
        morte_parp = 0.0
        if self.parp_ativo:
            morte_parp = self.k_morte_parp * self.parp_sensibilidade * massa
        
        # Morte por WEE1 inibidor
        morte_wee1 = 0.0
        if self.wee1_ativo:
            morte_wee1 = self.wee1_eficiencia * massa
        
        # Morte por siRNA anti-Sox2
        morte_sox2 = 0.0
        if self.sox2_ativo:
            morte_sox2 = self.sox2_eficiencia * massa
        
        dy[self.IDX_MASSA_TUMORAL] = crescimento - morte_basal - morte_cd8 - morte_parp - morte_wee1 - morte_sox2
        dy[self.IDX_MASSA_TUMORAL] = np.clip(dy[self.IDX_MASSA_TUMORAL], -massa*0.5, massa*0.3)
        
        return dy
    
    def ativar_checkpoint_inhibitor(self, tipo: str, concentracao_um: float, eficiencia: float):
        """
        Ativa checkpoint inhibitor (anti-PD-L1 ou anti-PD-1).
        
        Args:
            tipo: 'avelumab', 'atezolizumab', 'etc'
            concentracao_um: Concentração em μM
            eficiencia: Eficiência de bloqueio (0-1)
        """
        self.ici_ativo = True
        self.ici_tipo = tipo
        self.concentracao_ici_um = concentracao_um
        self.eficiencia_bloqueio_pdl1 = eficiencia
        
        if self.verbose:
            print(f"[{self.nome_modelo}] Checkpoint inhibitor ativado:")
            print(f"  Tipo: {tipo}")
            print(f"  Concentração: {concentracao_um:.2f} μM")
            print(f"  Eficiência de bloqueio PD-L1: {eficiencia*100:.0f}%")
    
    def desativar_checkpoint_inhibitor(self):
        """Desativa checkpoint inhibitor."""
        self.ici_ativo = False
        self.ici_tipo = None
        self.concentracao_ici_um = 0.0
        self.eficiencia_bloqueio_pdl1 = 0.0
        
        if self.verbose:
            print(f"[{self.nome_modelo}] Checkpoint inhibitor desativado")
    
    def ativar_inibidor_parp(self, concentracao_um: float, sensibilidade: float = 1.0):
        """Ativa inibidor de PARP (ex: Olaparibe, Niraparibe).
        
        Letalidade sintética: BRCA1+ → sensibilidade 4.0x
        """
        self.parp_ativo = True
        self.parp_concentracao = concentracao_um
        self.parp_sensibilidade = sensibilidade
        if self.verbose:
            print(f"[{self.nome_modelo}] PARP inibidor ativado: {concentracao_um:.2f} μM (sens={sensibilidade}x)")
    
    def ativar_inibidor_wee1(self, concentracao_um: float, eficiencia: float = 0.25):
        """Ativa inibidor de WEE1 (ex: Adavosertibe/AZD1775).
        
        TP53 mutante → eficiência 0.25
        """
        self.wee1_ativo = True
        self.wee1_concentracao = concentracao_um
        self.wee1_eficiencia = eficiencia
        if self.verbose:
            print(f"[{self.nome_modelo}] WEE1 inibidor ativado: {concentracao_um:.2f} μM (efic={eficiencia})")
    
    def ativar_sirna_sox2(self, eficiencia: float = 0.30):
        """Ativa siRNA anti-Sox2 (nanopartícula)."""
        self.sox2_ativo = True
        self.sox2_eficiencia = eficiencia
        if self.verbose:
            print(f"[{self.nome_modelo}] siRNA anti-Sox2 ativado (efic={eficiencia})")
    
    def obter_resumo_estado(self) -> dict:
        """Retorna resumo do estado atual para logging."""
        return {
            'tempo_h': self.tempo,
            'glicose_mm': self.estado[self.IDX_GLICOSE],
            'glutamina_mm': self.estado[self.IDX_GLUTAMINA],
            'lactato_mm': self.estado[self.IDX_LACTATO],
            'amonia_mm': self.estado[self.IDX_AMONIA],
            'ph': self.estado[self.IDX_PH],
            'pdl1_pct': self.estado[self.IDX_PDL1],
            'cd8_mm2': self.estado[self.IDX_CD8],
            'tregs_mm2': self.estado[self.IDX_TREGS],
            'il10_pg_ml': self.estado[self.IDX_IL10],
            'tgfb_pg_ml': self.estado[self.IDX_TGFB],
            'ifng_pg_ml': self.estado[self.IDX_IFNG],
            'massa_tumoral': self.estado[self.IDX_MASSA_TUMORAL],
        }
