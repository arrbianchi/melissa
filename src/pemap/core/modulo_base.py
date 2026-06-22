"""
Module interface system - the abstract base class for all PEMAP pipeline modules.

Each module has:
    - Identity (name, version, description)
    - LMO observability (RegistroLMO)
    - I/O schema
    - Dependencies (other module names)
    - Lifecycle: inicializar → executar → finalizar
"""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from typing import Any

from pemap.core.contexto import ContextoPipeline, ResultadoModulo
from pemap.core.status import StatusModulo
from pemap.lmo.registro import RegistroLMO


class ModuloPEMAP(ABC):
    """Abstract base class for all PEMAP pipeline modules.

    Subclasses must implement:
        - inicializar(): Set up the module before execution
        - executar(): Run the module's logic and return results

    The base class handles:
        - Status tracking (PENDENTE → INICIALIZANDO → EXECUTANDO → CONCLUIDO/FALHOU)
        - LMO observability (phase updates, event logging)
        - Execution timing
    """

    # Identity (subclasses must override these class attributes)
    nome: str = "modulo_base"
    versao: str = "0.1.0"
    descricao: str = "Módulo base do PEMAP"

    # Dependencies (names of modules this depends on)
    depende_de: list[str] = []

    # I/O schema (optional, for documentation and validation)
    entrada_schema: dict[str, str] = {}
    saida_schema: dict[str, str] = {}

    def __init__(self):
        self._status: StatusModulo = StatusModulo.PENDENTE
        self._lmo: RegistroLMO = self._criar_lmo_padrao()
        self._tempo_inicio: float = 0.0
        self._tempo_fim: float = 0.0

    def _criar_lmo_padrao(self) -> RegistroLMO:
        """Create a default LMO record for this module."""
        # Convert module name to LMO construction format
        construcao = self.nome.replace("_", "-")
        return RegistroLMO(
            modulo=self.nome,
            construcao=construcao,
            fase="início",
        )

    @property
    def status(self) -> StatusModulo:
        """Current module status."""
        return self._status

    @property
    def lmo(self) -> RegistroLMO:
        """The module's LMO observability record."""
        return self._lmo

    @property
    def tempo_execucao_s(self) -> float:
        """Execution time in seconds (0 if not yet executed)."""
        if self._tempo_fim > 0:
            return self._tempo_fim - self._tempo_inicio
        return 0.0

    @abstractmethod
    def inicializar(self, contexto: ContextoPipeline) -> None:
        """Initialize the module before execution.

        Args:
            contexto: The pipeline execution context
        """
        ...

    @abstractmethod
    def executar(self, contexto: ContextoPipeline) -> ResultadoModulo:
        """Execute the module's logic.

        Args:
            contexto: The pipeline execution context

        Returns:
            ResultadoModulo with the execution results
        """
        ...

    def finalizar(self) -> None:
        """Optional cleanup after execution. Override if needed."""
        pass

    def log_evento(self, evento: str, dados: dict[str, Any] | None = None) -> None:
        """Log an observability event to the LMO record."""
        self._lmo.registrar_evento(evento, dados)

    def registrar_bifurcacao(self, ponto: str, anterior: str, nova: str, impacto: str) -> None:
        """Register a bifurcation (decision point) in the LMO record."""
        from pemap.lmo.registro import Bifurcacao

        bif = Bifurcacao(
            ponto=ponto,
            condicao_anterior=anterior,
            condicao_nova=nova,
            impacto=impacto,
        )
        self._lmo.registrar_bifurcacao(bif)

    def _executar_com_tracking(self, contexto: ContextoPipeline) -> ResultadoModulo:
        """Execute the module with status tracking and timing.

        This is called by the pipeline executor, not by the module itself.
        """
        # Initialize
        self._status = StatusModulo.INICIALIZANDO
        self._lmo.atualizar_fase("início")
        self._lmo.registrar_evento("Inicializando módulo")
        self._tempo_inicio = time.time()

        try:
            self.inicializar(contexto)
            contexto.adicionar_log(self.nome, "Módulo inicializado")

            # Execute
            self._status = StatusModulo.EXECUTANDO
            self._lmo.atualizar_fase("meio")
            self._lmo.registrar_evento("Executando módulo")
            contexto.adicionar_log(self.nome, "Executando módulo")

            resultado = self.executar(contexto)

            # Finalize
            self.finalizar()
            self._tempo_fim = time.time()
            resultado.tempo_execucao_s = self.tempo_execucao_s
            resultado.lmo = self._lmo

            if resultado.sucesso:
                self._status = StatusModulo.CONCLUIDO
                self._lmo.atualizar_fase("completude")
                self._lmo.registrar_evento(
                    "Módulo concluído",
                    {"tempo_execucao_s": self.tempo_execucao_s},
                )
                contexto.adicionar_log(
                    self.nome,
                    f"Módulo concluído em {self.tempo_execucao_s:.2f}s",
                )
            else:
                self._status = StatusModulo.FALHOU
                self._lmo.registrar_evento(
                    "Módulo falhou",
                    {"erro": resultado.erro},
                )
                contexto.adicionar_log(
                    self.nome,
                    f"Módulo falhou: {resultado.erro}",
                    "ERROR",
                )

            return resultado

        except Exception as e:
            self._tempo_fim = time.time()
            self._status = StatusModulo.FALHOU
            self._lmo.registrar_evento("Exceção durante execução", {"erro": str(e)})
            contexto.adicionar_log(self.nome, f"Exceção: {e}", "ERROR")

            return ResultadoModulo(
                sucesso=False,
                erro=str(e),
                lmo=self._lmo,
                tempo_execucao_s=self.tempo_execucao_s,
            )

    def __repr__(self) -> str:
        return (
            f"{self.__class__.__name__}(nome='{self.nome}', "
            f"versao='{self.versao}', status='{self._status}')"
        )
