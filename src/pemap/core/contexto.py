"""
Pipeline execution context and result types.

ContextoPipeline is the shared state bag passed between modules during execution.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional

from pemap.core.status import StatusModulo
from pemap.lmo.registro import RegistroLMO


@dataclass
class ResultadoModulo:
    """Result of a single module execution."""

    sucesso: bool
    dados: dict[str, Any] = field(default_factory=dict)
    lmo: Optional[RegistroLMO] = None
    erro: Optional[str] = None
    tempo_execucao_s: float = 0.0

    @property
    def status(self) -> StatusModulo:
        """Derive status from success flag."""
        return StatusModulo.CONCLUIDO if self.sucesso else StatusModulo.FALHOU


class ContextoPipeline:
    """Shared execution context passed between pipeline modules.

    Contains:
        - perfil_paciente: The patient profile being analyzed
        - config: Layered configuration (ConfiguracaoCamadas)
        - resultados: Dictionary of module outputs (keyed by module name)
        - log: Execution log entries
        - tradutor: i18n translator instance
    """

    def __init__(
        self,
        perfil_paciente: Any = None,
        config: Any = None,
        tradutor: Any = None,
        repositorio: Any = None,
    ):
        self.perfil_paciente = perfil_paciente
        self.config = config
        self.tradutor = tradutor
        self.resultados: dict[str, ResultadoModulo] = {}
        self.log: list[dict[str, Any]] = []
        self.criado_em = datetime.now().isoformat()
        # --- Supabase integration ---
        # RepositorioPEMAP instance (None = no persistence)
        self.repositorio = repositorio
        # UUIDs set by IntegradorSupabase during pipeline execution
        self.run_uuid: str | None = None
        self.paciente_uuid: str | None = None
        # Tracks the most recent module execution UUID (for simulation
        # modules that need to link their state snapshots to a module)
        self._ultimo_modulo_uuid: str | None = None

    def obter_resultado(self, nome_modulo: str) -> Optional[ResultadoModulo]:
        """Get a previous module's result by name."""
        return self.resultados.get(nome_modulo)

    def obter_dados(self, nome_modulo: str) -> dict[str, Any]:
        """Get a previous module's output data. Returns empty dict if not found."""
        resultado = self.resultados.get(nome_modulo)
        return resultado.dados if resultado else {}

    def registrar_resultado(self, nome_modulo: str, resultado: ResultadoModulo) -> None:
        """Register a module's result."""
        self.resultados[nome_modulo] = resultado

    def adicionar_log(self, modulo: str, mensagem: str, nivel: str = "INFO") -> None:
        """Add a log entry."""
        self.log.append(
            {
                "timestamp": datetime.now().isoformat(),
                "modulo": modulo,
                "nivel": nivel,
                "mensagem": mensagem,
            }
        )

    def para_dict(self) -> dict[str, Any]:
        """Serialize context to dictionary for audit/reporting."""
        return {
            "criado_em": self.criado_em,
            "perfil_paciente": (
                self.perfil_paciente.model_dump()
                if hasattr(self.perfil_paciente, "model_dump")
                else str(self.perfil_paciente)
            ),
            "run_uuid": self.run_uuid,
            "paciente_uuid": self.paciente_uuid,
            "supabase_disponivel": self.repositorio is not None and getattr(
                self.repositorio, "disponivel", False
            ),
            "resultados": {
                nome: {
                    "sucesso": r.sucesso,
                    "dados": r.dados,
                    "erro": r.erro,
                    "tempo_execucao_s": r.tempo_execucao_s,
                }
                for nome, r in self.resultados.items()
            },
            "log": self.log,
        }
