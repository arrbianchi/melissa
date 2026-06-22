"""
PEMAP - Morpheus: Simulação de Rigidez da Matriz ECM e CAFs
============================================================

Morpheus modela a rigidez da matriz extracelular (ECM) e fibroblastos
associados a câncer (CAFs) que criam barreiras físicas contra terapias.

Variáveis de estado:
  y[0]: Rigidez da matriz (kPa)
  y[1]: Densidade de CAFs (células/mm²)
  y[2]: Colágeno tipo I (% da ECM)
  y[3]: MMP2 (ng/mL)
  y[4]: MMP9 (ng/mL)
  y[5]: TIMP1 (ng/mL)
  y[6]: TIMP2 (ng/mL)
  y[7]: TGF-β produzido por CAFs (pg/mL)
  y[8]: Concentração de fator de crescimento PDGF (pg/mL)
  y[9]: Massa tumoral (unidades relativas)

Dinâmica:
- MMPs degradam colágeno, reduzindo rigidez
- TIMPs inibem MMPs
- CAFs sintetizam colágeno em resposta a TGF-β
- Feedback positivo: rigidez → ativa fibroblastos → produzem TGF-β
- Inibidores (FAK, TGF-β) reduzem CAFs e síntese de colágeno

Autor: PEMAP Team
Data: 2026-04-27
"""

import numpy as np
from base_gemeo_digital import OsciladorBiologicoBase, ConfiguradorGemeoDigital


class Morpheus(OsciladorBiologicoBase):
    """Simulador de rigidez da matriz e dinâmica de CAFs."""
    
    # Índices de estado para clareza
    IDX_RIGIDEZ = 0
    IDX_CAFS = 1
    IDX_COLAGENO_I = 2
    IDX_MMP2 = 3
    IDX_MMP9 = 4
    IDX_TIMP1 = 5
    IDX_TIMP2 = 6
    IDX_TGFB = 7
    IDX_PDGF = 8
    IDX_MASSA_TUMORAL = 9
    NUM_ESTADOS = 10
    
    def __init__(self, config: ConfiguradorGemeoDigital, condicoes_iniciais: dict | None = None):
        """Inicializa modelo Morpheus.
        
        Args:
            config: Objeto ConfiguradorGemeoDigital
            condicoes_iniciais: Override de condições iniciais (opcional)
        """
        super().__init__(config, nome_modelo='Morpheus')
        self._condicoes_iniciais = condicoes_iniciais
        
        # Parâmetros da configuração
        self.rigidez_basal = config.obter('morpheus.rigidez.rigidez_basal_kpa')
        self.rigidez_tumor = config.obter('morpheus.rigidez.rigidez_tumor_kpa')
        self.densidade_cafs_basal = config.obter('morpheus.cafs.densidade_cafs_por_mm2')
        
        # Constantes de taxa (cinéticas)
        # Síntese e degradação de colágeno
        self.k_sintese_colageno = 0.05    # Taxa de síntese por CAF
        self.k_degradacao_mmp = 0.02      # Taxa degradação por MMP
        self.k_inhibicao_timp = 0.03      # Taxa de inibição por TIMP
        
        # Produção de citocinas
        self.k_producao_tgfb_basal = 10.0  # pg/mL/h
        self.k_producao_tgfb_caf = 2.0     # Por CAF ativo
        self.k_clearance_tgfb = 0.01       # Clearance de TGF-β
        
        # MMPs (baseline + indução)
        self.k_producao_mmp2_basal = 1.0
        self.k_producao_mmp2_induzido = 0.5  # Por unidade de TGF-β
        self.k_clearance_mmp2 = 0.05        # MMP2 é clearado
        
        self.k_producao_mmp9_basal = 0.5
        self.k_producao_mmp9_induzido = 0.3
        self.k_clearance_mmp9 = 0.04
        
        # TIMPs (inibitórios)
        self.k_producao_timp1_basal = 2.0
        self.k_inhibicao_timp1_por_mmp = 0.02
        self.k_clearance_timp1 = 0.01
        
        # Dinâmica de CAFs
        self.k_proliferacao_caf = 0.001     # Proliferação basal (lenta)
        self.k_ativacao_caf_por_tgfb = 0.0001  # Ativação por TGF-β
        self.k_morte_caf_basal = 0.0001     # Morte basal
        
        # Resposta a terapia (FAK inibidor)
        self.fak_inibidor_ativo = False
        self.concentracao_fak = 0.0
        self.k_morte_caf_fak = 0.1         # Morte induzida por FAK
        
        # Terapias de letalidade sintética (Fase 03)
        self.parp_ativo = False
        self.parp_concentracao = 0.0
        self.parp_sensibilidade = 1.0      # 1.0x normal, 4.0x BRCA1+HRD+
        self.k_morte_parp = 0.15            # Taxa base de morte por PARP
        
        self.wee1_ativo = False
        self.wee1_concentracao = 0.0
        self.wee1_eficiencia = 0.0          # 0.25 para TP53 mutante
        
        self.sox2_ativo = False
        self.sox2_eficiencia = 0.0          # 0.30 base
        
        # Parâmetros de massa tumoral
        self.k_crescimento_tumor = 0.003   # Crescimento basal (divisão ~24h)
        self.k_morte_tumor_basal = 0.001   # Morte basal
        
    def inicializar_estado(self):
        """Inicializa vetor de estado."""
        self.estado = np.zeros(self.NUM_ESTADOS)
        
        ci = self._condicoes_iniciais or {}
        
        # Rigidez próxima ao basal, pois iniciam sem terapia
        rigidez_inicial = ci.get('rigidez', self.rigidez_basal + 0.5 * (self.rigidez_tumor - self.rigidez_basal))
        self.estado[self.IDX_RIGIDEZ] = rigidez_inicial
        
        # Densidade de CAFs aumentada
        self.estado[self.IDX_CAFS] = ci.get('cafs', 0.8 * self.densidade_cafs_basal)
        
        # Colágeno tipo I ~35% da matriz (HGSOC duro)
        self.estado[self.IDX_COLAGENO_I] = ci.get('colageno_i', 35.0)
        
        # Enzimas em equilíbrio
        self.estado[self.IDX_MMP2] = ci.get('mmp2', 100.0)
        self.estado[self.IDX_MMP9] = ci.get('mmp9', 80.0)
        self.estado[self.IDX_TIMP1] = ci.get('timp1', 60.0)
        self.estado[self.IDX_TIMP2] = ci.get('timp2', 50.0)
        
        # Citocinas
        self.estado[self.IDX_TGFB] = ci.get('tgfb', 80.0)
        self.estado[self.IDX_PDGF] = ci.get('pdgf', 50.0)
        
        # Massa tumoral inicial
        self.estado[self.IDX_MASSA_TUMORAL] = ci.get('massa_tumoral', 100.0)
        
        if self.verbose:
            print(f"[{self.nome_modelo}] Estado inicial:")
            print(f"  Rigidez: {self.estado[self.IDX_RIGIDEZ]:.1f} kPa")
            print(f"  CAFs: {self.estado[self.IDX_CAFS]:.0f} células/mm²")
            print(f"  Colágeno I: {self.estado[self.IDX_COLAGENO_I]:.1f}%")
            print(f"  TGF-β: {self.estado[self.IDX_TGFB]:.1f} pg/mL")
    
    def calcular_derivadas(self, estado: np.ndarray, tempo: float) -> np.ndarray:
        """
        Calcula dy/dt baseado em Morpheus.
        
        Dinâmica:
        1. Rigidez aumenta com colágeno, diminui com MMPs
        2. CAFs proliferam em resposta a TGF-β e rigidez
        3. TGF-β é produzido por CAFs ativados
        4. MMPs (MMP2, MMP9) são induzidas por citocinas
        5. TIMPs inibem MMPs
        """
        dy = np.zeros_like(estado)
        
        # Extrair variáveis
        rigidez = estado[self.IDX_RIGIDEZ]
        cafs = estado[self.IDX_CAFS]
        colageno_i = estado[self.IDX_COLAGENO_I]
        mmp2 = estado[self.IDX_MMP2]
        mmp9 = estado[self.IDX_MMP9]
        timp1 = estado[self.IDX_TIMP1]
        timp2 = estado[self.IDX_TIMP2]
        tgfb = estado[self.IDX_TGFB]
        pdgf = estado[self.IDX_PDGF]
        
        # ====================================================================
        # 1. DINÂMICA DE RIGIDEZ
        # ====================================================================
        # Rigidez correlaciona-se com colágeno: d(Rigidez)/dt ∝ síntese - degradação
        # Colágeno sintetizado por CAFs, degradado por MMPs
        
        # Taxa de síntese de colágeno por CAFs (proporcional a TGF-β)
        sintese_colageno = self.k_sintese_colageno * cafs * (1.0 + 0.1 * tgfb / 100.0)
        
        # Taxa de degradação por MMPs (Michaelis-Menten simplificado)
        atividade_mmp = (mmp2 + mmp9) / 100.0  # Normalizar
        inibicao_timp = (timp1 + timp2) / 100.0
        
        # Net MMP activity = MMP - inhibition
        atividade_mmp_net = max(0, atividade_mmp - 0.5 * inibicao_timp)
        degradacao_colageno = self.k_degradacao_mmp * atividade_mmp_net * colageno_i
        
        # Taxa de mudança de colágeno (%)
        dy[self.IDX_COLAGENO_I] = sintese_colageno - degradacao_colageno
        dy[self.IDX_COLAGENO_I] = np.clip(dy[self.IDX_COLAGENO_I], -1.0, 2.0)  # Limitar taxa
        
        # Rigidez aumenta com colágeno (sigmóide)
        # Rigidez = Rigidez_basal + (Rigidez_tumor - Rigidez_basal) * sigmoid(colágeno)
        rigidez_target = self.rigidez_basal + (self.rigidez_tumor - self.rigidez_basal) * \
                         self._sigmoid(colageno_i - 15, k=1.0)  # Ponto de inflexão ~15%
        
        tau_rigidez = 10.0  # Constante de tempo (horas)
        dy[self.IDX_RIGIDEZ] = (rigidez_target - rigidez) / tau_rigidez
        
        # ====================================================================
        # 2. DINÂMICA DE CAFs
        # ====================================================================
        # CAFs proliferam em resposta a TGF-β e rigidez (feedback)
        proliferacao_caf = self.k_proliferacao_caf * cafs + \
                          self.k_ativacao_caf_por_tgfb * cafs * tgfb
        
        # Morte basal + morte por FAK inibidor (se ativo)
        morte_caf = self.k_morte_caf_basal * cafs
        if self.fak_inibidor_ativo:
            morte_caf += self.k_morte_caf_fak * self.concentracao_fak * cafs
        
        dy[self.IDX_CAFS] = proliferacao_caf - morte_caf
        dy[self.IDX_CAFS] = np.clip(dy[self.IDX_CAFS], -cafs*0.5, cafs*0.2)  # Limitar
        
        # ====================================================================
        # 3. PRODUÇÃO E CLEARANCE DE TGF-β
        # ====================================================================
        # TGF-β basal + induzido por CAFs ativados (responsivos a rigidez)
        ativacao_caf = self._sigmoid(rigidez - 5.0, k=0.5)  # CAFs ativam com rigidez > 5 kPa
        producao_tgfb = self.k_producao_tgfb_basal + self.k_producao_tgfb_caf * cafs * ativacao_caf
        
        clearance_tgfb = self.k_clearance_tgfb * tgfb
        dy[self.IDX_TGFB] = producao_tgfb - clearance_tgfb
        
        # ====================================================================
        # 4. METALOPROTEINASES (MMP2, MMP9)
        # ====================================================================
        # MMPs induzidas por TGF-β e citocinas inflamatórias
        
        # MMP2
        producao_mmp2 = self.k_producao_mmp2_basal + self.k_producao_mmp2_induzido * tgfb
        clearance_mmp2 = self.k_clearance_mmp2 * mmp2
        inibicao_mmp2_por_timp = 0.01 * timp1 * mmp2 / 100.0  # Competição
        
        dy[self.IDX_MMP2] = producao_mmp2 - clearance_mmp2 - inibicao_mmp2_por_timp
        dy[self.IDX_MMP2] = np.clip(dy[self.IDX_MMP2], -mmp2*0.5, mmp2*0.3)
        
        # MMP9
        producao_mmp9 = self.k_producao_mmp9_basal + self.k_producao_mmp9_induzido * tgfb
        clearance_mmp9 = self.k_clearance_mmp9 * mmp9
        inibicao_mmp9_por_timp = 0.01 * timp2 * mmp9 / 100.0
        
        dy[self.IDX_MMP9] = producao_mmp9 - clearance_mmp9 - inibicao_mmp9_por_timp
        dy[self.IDX_MMP9] = np.clip(dy[self.IDX_MMP9], -mmp9*0.5, mmp9*0.3)
        
        # ====================================================================
        # 5. INIBIDORES DE METALOPROTEINASES (TIMP1, TIMP2)
        # ====================================================================
        # TIMPs produzidos constitutivamente e aumentam com inibição de MMPs
        
        # TIMP1
        producao_timp1 = self.k_producao_timp1_basal + 0.5 * (mmp2 + mmp9) / 100.0
        clearance_timp1 = self.k_clearance_timp1 * timp1
        dy[self.IDX_TIMP1] = producao_timp1 - clearance_timp1
        
        # TIMP2 (similar)
        producao_timp2 = self.k_producao_timp1_basal + 0.3 * mmp2 / 100.0
        clearance_timp2 = self.k_clearance_timp1 * timp2  # Mesmo clearance
        dy[self.IDX_TIMP2] = producao_timp2 - clearance_timp2
        
        # ====================================================================
        # 6. PDGF (CRESCIMENTO FIBROBLÁSTICO)
        # ====================================================================
        # PDGF segue CAFs: aumenta com proliferação
        producao_pdgf = 0.1 * cafs * (1.0 + 0.05 * tgfb / 100.0)
        clearance_pdgf = 0.02 * pdgf
        dy[self.IDX_PDGF] = producao_pdgf - clearance_pdgf
        
        # ====================================================================
        # 7. MASSA TUMORAL
        # ====================================================================
        # Crescimento depende de rigidez (mecanosensing) e nutrientes
        massa = estado[self.IDX_MASSA_TUMORAL]
        fator_rigidez = self._sigmoid(rigidez - 5.0, k=0.3)  # Cresce melhor em matriz rígida
        crescimento = self.k_crescimento_tumor * massa * fator_rigidez
        
        # Morte basal
        morte_basal = self.k_morte_tumor_basal * massa
        
        # Morte por PARP inibidor (letalidade sintética)
        morte_parp = 0.0
        if self.parp_ativo:
            morte_parp = self.k_morte_parp * self.parp_sensibilidade * massa
        
        # Morte por WEE1 inibidor (depende de TP53 mutante)
        morte_wee1 = 0.0
        if self.wee1_ativo:
            morte_wee1 = self.wee1_eficiencia * massa
        
        # Morte por siRNA anti-Sox2 (CSC targeting)
        morte_sox2 = 0.0
        if self.sox2_ativo:
            morte_sox2 = self.sox2_eficiencia * massa
        
        dy[self.IDX_MASSA_TUMORAL] = crescimento - morte_basal - morte_parp - morte_wee1 - morte_sox2
        dy[self.IDX_MASSA_TUMORAL] = np.clip(dy[self.IDX_MASSA_TUMORAL], -massa*0.5, massa*0.3)
        
        return dy
    
    @staticmethod
    def _sigmoid(x, k=1.0, x0=0.0):
        """Função sigmóide: 1 / (1 + exp(-k*(x - x0)))."""
        return 1.0 / (1.0 + np.exp(-k * (x - x0)))
    
    def ativar_inibidor_fak(self, concentracao_um: float):
        """
        Ativa inibidor de FAK (ex: Defantinibe, VS-6063).
        FAK é essencial para adesão e migração de CAFs.
        """
        self.fak_inibidor_ativo = True
        self.concentracao_fak = concentracao_um
        
        if self.verbose:
            print(f"[{self.nome_modelo}] FAK inibidor ativado: {concentracao_um:.2f} μM")
    
    def desativar_inibidor_fak(self):
        """Desativa inibidor de FAK."""
        self.fak_inibidor_ativo = False
        self.concentracao_fak = 0.0
        
        if self.verbose:
            print(f"[{self.nome_modelo}] FAK inibidor desativado")
    
    def ativar_inibidor_parp(self, concentracao_um: float, sensibilidade: float = 1.0):
        """Ativa inibidor de PARP (ex: Olaparibe, Niraparibe).
        
        Letalidade sintética: BRCA1+ → sensibilidade 4.0x
        
        Args:
            concentracao_um: Concentração em μM
            sensibilidade: Multiplicador de sensibilidade (1.0 normal, 4.0 BRCA1+HRD+)
        """
        self.parp_ativo = True
        self.parp_concentracao = concentracao_um
        self.parp_sensibilidade = sensibilidade
        if self.verbose:
            print(f"[{self.nome_modelo}] PARP inibidor ativado: {concentracao_um:.2f} μM (sens={sensibilidade}x)")
    
    def ativar_inibidor_wee1(self, concentracao_um: float, eficiencia: float = 0.25):
        """Ativa inibidor de WEE1 (ex: Adavosertibe/AZD1775).
        
        TP53 mutante → eficiência 0.25 (células não podem parar em G2/M)
        
        Args:
            concentracao_um: Concentração em μM
            eficiencia: Eficiência de morte (0.25 para TP53 mutante)
        """
        self.wee1_ativo = True
        self.wee1_concentracao = concentracao_um
        self.wee1_eficiencia = eficiencia
        if self.verbose:
            print(f"[{self.nome_modelo}] WEE1 inibidor ativado: {concentracao_um:.2f} μM (efic={eficiencia})")
    
    def ativar_sirna_sox2(self, eficiencia: float = 0.30):
        """Ativa siRNA anti-Sox2 (nanopartícula).
        
        Args:
            eficiencia: Eficiência de eliminação de CSCs (0.30 base)
        """
        self.sox2_ativo = True
        self.sox2_eficiencia = eficiencia
        if self.verbose:
            print(f"[{self.nome_modelo}] siRNA anti-Sox2 ativado (efic={eficiencia})")
    
    def obter_resumo_estado(self) -> dict:
        """Retorna resumo do estado atual para logging."""
        return {
            'tempo_h': self.tempo,
            'rigidez_kpa': self.estado[self.IDX_RIGIDEZ],
            'cafs_mm2': self.estado[self.IDX_CAFS],
            'colageno_i_pct': self.estado[self.IDX_COLAGENO_I],
            'mmp2_ng_ml': self.estado[self.IDX_MMP2],
            'mmp9_ng_ml': self.estado[self.IDX_MMP9],
            'timp1_ng_ml': self.estado[self.IDX_TIMP1],
            'tgfb_pg_ml': self.estado[self.IDX_TGFB],
            'massa_tumoral': self.estado[self.IDX_MASSA_TUMORAL],
        }
