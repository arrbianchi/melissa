"""
Protocol manager for PEMAP therapeutic phases.

Coordinates the execution of the 3-phase treatment protocol,
managing phase transitions and coupling between models.
"""

from __future__ import annotations

from typing import Any

from pemap.core.contexto import ContextoPipeline
from pemap.modulos.fase_terapeutica import FaseTerapeutica


class GerenciadorProtocolo:
    """Manages the execution of therapeutic phases.

    Executes phases in order, running model coupling between each step.
    """

    def __init__(self, fases: list[FaseTerapeutica] | None = None):
        """
        Args:
            fases: List of therapeutic phases. If None, uses default 3-phase protocol.
        """
        if fases is None:
            from pemap.modulos.fase_terapeutica import (
                Fase01Desmascaramento,
                Fase02Destruicao,
                Fase03Incineracao,
            )
            fases = [
                Fase01Desmascaramento(),
                Fase02Destruicao(),
                Fase03Incineracao(),
            ]
        self.fases = fases
        self._modelos: dict[str, Any] = {}

    def registrar_modelo(self, nome: str, modelo: Any) -> None:
        """Register a model instance for use by phases.

        Args:
            nome: Model name ("morpheus", "vivarium", "acoplamento")
            modelo: Model instance
        """
        self._modelos[nome] = modelo

    def executar_protocolo(
        self, contexto: ContextoPipeline
    ) -> ContextoPipeline:
        """Execute the complete therapeutic protocol.

        Args:
            contexto: Pipeline execution context

        Returns:
            Updated context with phase results
        """
        contexto.adicionar_log(
            "protocolo",
            f"Iniciando protocolo com {len(self.fases)} fases",
        )

        duracao_total = 0
        fases_ativas = 0

        for fase in self.fases:
            # Configure the phase
            fase.configurar(contexto)

            if not fase.ativada:
                contexto.adicionar_log(
                    "protocolo",
                    f"Fase '{fase.nome}' desativada — pulando",
                    "WARN",
                )
                contexto.resultados[fase.nome] = {
                    "ativada": False,
                    **fase.resumo(),
                }
                continue

            fases_ativas += 1
            duracao_total += fase.duracao_dias
            contexto.adicionar_log(
                "protocolo",
                f"Executando {fase.nome} ({fase.duracao_dias} dias)",
            )

            # Execute each day
            for dia in range(fase.duracao_dias):
                resultado_ciclo = fase.executar_ciclo(self._modelos, dia)

                # Run coupling step if available
                acoplamento = self._modelos.get("acoplamento")
                if acoplamento:
                    passos_por_dia = int(24.0 / self._modelos["morpheus"].dt)
                    for _ in range(passos_por_dia):
                        acoplamento.acoplar_passo()

            # Store phase results
            contexto.resultados[fase.nome] = {
                "ativada": True,
                **fase.resumo(),
            }
            contexto.adicionar_log(
                "protocolo",
                f"Fase '{fase.nome}' concluída",
            )

        # Summary
        contexto.resultados["protocolo_resumo"] = {
            "fases_ativas": fases_ativas,
            "duracao_total_dias": duracao_total,
            "fases": [f.resumo() for f in self.fases if f.ativada],
        }

        contexto.adicionar_log(
            "protocolo",
            f"Protocolo concluído: {fases_ativas} fases, {duracao_total} dias",
        )

        return contexto

    @property
    def duracao_total_dias(self) -> int:
        """Total duration of all active phases."""
        return sum(f.duracao_dias for f in self.fases if f.ativada)
