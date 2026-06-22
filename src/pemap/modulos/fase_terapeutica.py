"""
Therapeutic protocol system for PEMAP.

Defines the 3-phase treatment protocol:
    Phase 01: Immune Unmasking (Avelumab / anti-PD-L1)
    Phase 02: Stromal Destruction (Defactinib / FAK inhibitor)
    Phase 03: CSC Incineration (Olaparib + Adavosertib + siRNA-Sox2)

Each phase is configurable and can be enabled/disabled based on
the patient's genomic profile.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from pemap.core.contexto import ContextoPipeline


class FaseTerapeutica(ABC):
    """Abstract base class for a therapeutic phase.

    Each phase has:
        - A name and duration
        - A configurar() method to set up based on patient profile
        - An executar_ciclo() method to run one day of treatment
        - A resumo() method to return results
    """

    nome: str = "fase_base"
    duracao_dias: int = 0
    descricao: str = ""

    def __init__(self):
        self.dia_atual: int = 0
        self.massa_tumoral_inicial: float = 0.0
        self.massa_tumoral_final: float = 0.0
        self._ativada: bool = True

    @property
    def ativada(self) -> bool:
        """Whether this phase is activated for the current patient."""
        return self._ativada

    @abstractmethod
    def configurar(self, contexto: ContextoPipeline) -> None:
        """Configure the phase based on patient profile and context.

        Args:
            contexto: Pipeline execution context with patient profile
        """
        ...

    @abstractmethod
    def executar_ciclo(self, modelos: dict[str, Any], dia: int) -> dict[str, Any]:
        """Execute one day of the therapeutic phase.

        Args:
            modelos: Dictionary of model instances (morpheus, vivarium, acoplamento)
            dia: Day number (0-indexed)

        Returns:
            Dictionary with cycle results
        """
        ...

    def resumo(self) -> dict[str, Any]:
        """Return a summary of the phase execution."""
        reducao = 0.0
        if self.massa_tumoral_inicial > 0:
            reducao = (
                (self.massa_tumoral_inicial - self.massa_tumoral_final)
                / self.massa_tumoral_inicial
                * 100.0
            )
        return {
            "nome": self.nome,
            "duracao_dias": self.duracao_dias,
            "ativada": self._ativada,
            "massa_tumoral_inicial": self.massa_tumoral_inicial,
            "massa_tumoral_final": self.massa_tumoral_final,
            "reducao_percentual": reducao,
        }


class Fase01Desmascaramento(FaseTerapeutica):
    """Phase 01: Immune Unmasking via anti-PD-L1 (Avelumab).

    Activates checkpoint inhibitor to block PD-L1, allowing CD8+ T cells
    to recognize and attack tumor cells. Duration: 42 days (6 cycles Q2W).
    """

    nome = "fase_01_desmascaramento"
    duracao_dias = 42
    descricao = "Immune unmasking via anti-PD-L1 (Avelumab)"

    def __init__(self):
        super().__init__()
        self.ici_tipo = "avelumab"
        self.dose_mg_kg = 10.0
        self.intervalo_dias = 14  # Q2W
        self.concentracao_um = 1.2
        self.eficiencia_bloqueio = 0.9

    def configurar(self, contexto: ContextoPipeline) -> None:
        """Configure Phase 01 based on patient PD-L1 expression."""
        perfil = contexto.perfil_paciente
        if perfil is None:
            return

        # Adjust efficiency based on PD-L1 expression
        pdl1 = perfil.pdl1_percentual
        if pdl1 < 10:
            self._ativada = False
            contexto.adicionar_log(
                self.nome,
                f"Desativada: PD-L1 muito baixo ({pdl1:.1f}%)",
            )
        else:
            self._ativada = True
            contexto.adicionar_log(
                self.nome,
                f"Ativada: PD-L1 = {pdl1:.1f}%, ICI = {self.ici_tipo}",
            )

    def executar_ciclo(self, modelos: dict[str, Any], dia: int) -> dict[str, Any]:
        """Execute one day of Phase 01."""
        vivarium = modelos.get("vivarium")
        if vivarium is None:
            return {"erro": "Vivarium não disponível"}

        self.dia_atual = dia

        # Record initial mass on day 0
        if dia == 0:
            self.massa_tumoral_inicial = float(
                vivarium.estado[vivarium.IDX_MASSA_TUMORAL]
            )

        # Administer ICI every `intervalo_dias` days
        if dia % self.intervalo_dias == 0:
            vivarium.ativar_checkpoint_inhibitor(
                tipo=self.ici_tipo,
                concentracao_um=self.concentracao_um,
                eficiencia=self.eficiencia_bloqueio,
            )

        # Run simulation for 1 day (24h / dt steps)
        passos_por_dia = int(24.0 / vivarium.dt)
        vivarium.evolucionar_rk45(n_passos=passos_por_dia)

        # Run coupling if available
        acoplamento = modelos.get("acoplamento")
        if acoplamento:
            for _ in range(passos_por_dia):
                pass  # Coupling done externally in gerenciador

        # Record final mass
        if dia == self.duracao_dias - 1:
            self.massa_tumoral_final = float(
                vivarium.estado[vivarium.IDX_MASSA_TUMORAL]
            )

        return {
            "dia": dia,
            "ici_administrado": dia % self.intervalo_dias == 0,
            "massa_tumoral": float(vivarium.estado[vivarium.IDX_MASSA_TUMORAL]),
        }


class Fase02Destruicao(FaseTerapeutica):
    """Phase 02: Stromal Destruction via FAK inhibitor (Defactinib).

    Reduces CAF viability and ECM rigidity, preparing the terrain
    for Phase 03 drug penetration. Duration: 30 days.
    """

    nome = "fase_02_destruicao"
    duracao_dias = 30
    descricao = "Stromal destruction via FAK inhibitor (Defactinib)"

    def __init__(self):
        super().__init__()
        self.fak_tipo = "defantinibe"
        self.dose_mg_dia = 400.0
        self.concentracao_um = 1.0

    def configurar(self, contexto: ContextoPipeline) -> None:
        """Configure Phase 02 — always activated for HGSOC."""
        self._ativada = True
        contexto.adicionar_log(
            self.nome,
            f"Ativada: FAK inibidor = {self.fak_tipo}, {self.dose_mg_dia} mg/dia",
        )

    def executar_ciclo(self, modelos: dict[str, Any], dia: int) -> dict[str, Any]:
        """Execute one day of Phase 02."""
        morpheus = modelos.get("morpheus")
        if morpheus is None:
            return {"erro": "Morpheus não disponível"}

        self.dia_atual = dia

        if dia == 0:
            self.massa_tumoral_inicial = float(
                morpheus.estado[morpheus.IDX_MASSA_TUMORAL]
            )

        # Activate FAK inhibitor (continuous daily dosing)
        if dia == 0:
            morpheus.ativar_inibidor_fak(self.concentracao_um)

        # Run simulation for 1 day
        passos_por_dia = int(24.0 / morpheus.dt)
        morpheus.evolucionar_rk45(n_passos=passos_por_dia)

        if dia == self.duracao_dias - 1:
            self.massa_tumoral_final = float(
                morpheus.estado[morpheus.IDX_MASSA_TUMORAL]
            )

        return {
            "dia": dia,
            "fak_ativo": True,
            "rigidez": float(morpheus.estado[morpheus.IDX_RIGIDEZ]),
            "massa_tumoral": float(morpheus.estado[morpheus.IDX_MASSA_TUMORAL]),
        }


class Fase03Incineracao(FaseTerapeutica):
    """Phase 03: CSC Incineration via synthetic lethality.

    Combines:
        - PARP inhibitor (Olaparib): BRCA1+ → 4.0x sensitivity
        - WEE1 inhibitor (Adavosertib): TP53 mutant → 0.25 efficiency
        - siRNA anti-Sox2: CSC targeting → 0.30 efficiency

    Only activated when BRCA1+ AND HRD+ (PARP sensitivity >= 4.0x).
    Duration: 21 days.
    """

    nome = "fase_03_incineracao"
    duracao_dias = 21
    descricao = "CSC incineration via PARP + WEE1 + anti-Sox2"

    def __init__(self):
        super().__init__()
        self.parp_tipo = "olaparibe"
        self.parp_dose_mg_dia = 400.0
        self.parp_concentracao_um = 1.5
        self.parp_sensibilidade = 4.0  # BRCA1+ + HRD+ = 4.0x

        self.wee1_tipo = "adavosertibe"
        self.wee1_dose_mg_dia = 225.0
        self.wee1_concentracao_um = 0.8
        self.wee1_eficiencia = 0.25  # TP53 mutant

        self.sox2_eficiencia = 0.30

    def configurar(self, contexto: ContextoPipeline) -> None:
        """Configure Phase 03 — only if BRCA1+ and HRD+ confirmed."""
        perfil = contexto.perfil_paciente
        if perfil is None:
            self._ativada = False
            return

        if perfil.fase03_validada:
            self._ativada = True
            self.parp_sensibilidade = perfil.parp_sensibilidade
            contexto.adicionar_log(
                self.nome,
                f"VALIDADA: PARP sens={self.parp_sensibilidade}x, "
                f"WEE1 efic={self.wee1_eficiencia}, Sox2 efic={self.sox2_eficiencia}",
            )
            # Register bifurcation
            from pemap.lmo.registro import Bifurcacao

            if hasattr(contexto, "_lmo_atual") and contexto._lmo_atual:
                contexto._lmo_atual.registrar_bifurcacao(
                    Bifurcacao(
                        ponto="BRCA1+ + HRD+ → Fase 03 validada",
                        condicao_anterior="BRCA wildtype, Fase 03 desabilitada",
                        condicao_nova="BRCA1 POSITIVO + HRD POSITIVO, Fase 03 ativada",
                        impacto=f"PARP sensibilidade {self.parp_sensibilidade}x",
                    )
                )
        else:
            self._ativada = False
            contexto.adicionar_log(
                self.nome,
                "Desativada: BRCA1/HRD não confirmados",
                "WARN",
            )

    def executar_ciclo(self, modelos: dict[str, Any], dia: int) -> dict[str, Any]:
        """Execute one day of Phase 03."""
        morpheus = modelos.get("morpheus")
        vivarium = modelos.get("vivarium")
        if morpheus is None or vivarium is None:
            return {"erro": "Modelos não disponíveis"}

        self.dia_atual = dia

        if dia == 0:
            self.massa_tumoral_inicial = float(
                morpheus.estado[morpheus.IDX_MASSA_TUMORAL]
            )

        # Activate all therapies on day 0
        if dia == 0:
            morpheus.ativar_inibidor_parp(
                self.parp_concentracao_um, self.parp_sensibilidade
            )
            morpheus.ativar_inibidor_wee1(
                self.wee1_concentracao_um, self.wee1_eficiencia
            )
            morpheus.ativar_sirna_sox2(self.sox2_eficiencia)

            vivarium.ativar_inibidor_parp(
                self.parp_concentracao_um, self.parp_sensibilidade
            )
            vivarium.ativar_inibidor_wee1(
                self.wee1_concentracao_um, self.wee1_eficiencia
            )
            vivarium.ativar_sirna_sox2(self.sox2_eficiencia)

        # Run simulation for 1 day
        passos_por_dia = int(24.0 / morpheus.dt)
        morpheus.evolucionar_rk45(n_passos=passos_por_dia)
        vivarium.evolucionar_rk45(n_passos=passos_por_dia)

        if dia == self.duracao_dias - 1:
            self.massa_tumoral_final = float(
                morpheus.estado[morpheus.IDX_MASSA_TUMORAL]
            )

        # Calculate combined death (for reporting)
        parp_morte = 0.15 * self.parp_sensibilidade
        wee1_morte = self.wee1_eficiencia
        sox2_morte = self.sox2_eficiencia
        morte_combinada = 1 - (1 - parp_morte) * (1 - wee1_morte) * (1 - sox2_morte)

        return {
            "dia": dia,
            "massa_tumoral": float(morpheus.estado[morpheus.IDX_MASSA_TUMORAL]),
            "morte_combinada_pct": morte_combinada * 100,
        }
