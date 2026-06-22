"""
Status tracking for pipeline modules.

Maps to LMO phases: início → meio → completude
"""

from enum import Enum


class StatusModulo(str, Enum):
    """Lifecycle status of a pipeline module.

    Maps to LMO phases:
        PENDENTE     → início (not yet started)
        INICIALIZANDO → início (initializing)
        EXECUTANDO   → meio (executing)
        CONCLUIDO    → completude (finished successfully)
        FALHOU       → (error state, no LMO equivalent)
    """

    PENDENTE = "pendente"
    INICIALIZANDO = "inicializando"
    EXECUTANDO = "executando"
    CONCLUIDO = "concluido"
    FALHOU = "falhou"

    @property
    def fase_lmo(self) -> str:
        """Map status to LMO phase."""
        mapping = {
            StatusModulo.PENDENTE: "início",
            StatusModulo.INICIALIZANDO: "início",
            StatusModulo.EXECUTANDO: "meio",
            StatusModulo.CONCLUIDO: "completude",
            StatusModulo.FALHOU: "meio",  # Failed during execution
        }
        return mapping[self]

    def __str__(self) -> str:
        return self.value
