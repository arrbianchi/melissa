"""
Pipeline DAG executor with topological sort, cycle detection, and partial execution.
"""

from __future__ import annotations

from collections import defaultdict, deque
from datetime import datetime
from typing import Optional

from pemap.core.contexto import ContextoPipeline, ResultadoModulo
from pemap.core.modulo_base import ModuloPEMAP
from pemap.core.registro_pipeline import RegistroPipeline


class CicloDetectadoError(Exception):
    """Raised when a cycle is detected in the module dependency graph."""

    def __init__(self, ciclo: list[str]):
        self.ciclo = ciclo
        super().__init__(
            f"Ciclo detectado no grafo de dependências: {' → '.join(ciclo)}"
        )


class ModuloNaoEncontradoError(Exception):
    """Raised when a referenced module is not registered."""

    pass


class PipelineDAG:
    """Directed Acyclic Graph executor for PEMAP pipeline modules.

    Features:
        - Topological sort using Kahn's algorithm
        - Cycle detection
        - Partial execution (run up to a specific module)
        - Failure propagation (stops on first failure)
        - Execution audit trail (RegistroPipeline)
    """

    def __init__(self):
        self._modulos: dict[str, ModuloPEMAP] = {}
        self._registro: RegistroPipeline = RegistroPipeline()

    def registrar_modulo(self, modulo: ModuloPEMAP) -> "PipelineDAG":
        """Register a module in the pipeline.

        Args:
            modulo: The module to register

        Returns:
            self (for method chaining)

        Raises:
            ValueError: If a module with the same name is already registered
        """
        if modulo.nome in self._modulos:
            raise ValueError(f"Módulo já registrado: {modulo.nome}")
        self._modulos[modulo.nome] = modulo
        return self

    def obter_modulo(self, nome: str) -> Optional[ModuloPEMAP]:
        """Get a registered module by name."""
        return self._modulos.get(nome)

    def listar_modulos(self) -> list[str]:
        """List all registered module names."""
        return list(self._modulos.keys())

    def validar(self) -> list[str]:
        """Validate the DAG: check for cycles and missing dependencies.

        Returns:
            Topologically sorted list of module names

        Raises:
            ModuloNaoEncontradoError: If a dependency is not registered
            CicloDetectadoError: If a cycle is detected
        """
        # Check all dependencies exist
        for nome, modulo in self._modulos.items():
            for dep in modulo.depende_de:
                if dep not in self._modulos:
                    raise ModuloNaoEncontradoError(
                        f"Módulo '{nome}' depende de '{dep}', mas '{dep}' não está registrado"
                    )

        # Topological sort with cycle detection (Kahn's algorithm)
        ordem = self._ordem_topologica()
        return ordem

    def _ordem_topologica(self) -> list[str]:
        """Perform topological sort using Kahn's algorithm.

        Returns:
            Topologically sorted list of module names

        Raises:
            CicloDetectadoError: If a cycle is detected
        """
        # Build adjacency list and in-degree count
        grafo: dict[str, list[str]] = defaultdict(list)
        in_grau: dict[str, int] = {nome: 0 for nome in self._modulos}

        for nome, modulo in self._modulos.items():
            for dep in modulo.depende_de:
                grafo[dep].append(nome)
                in_grau[nome] += 1

        # Start with nodes that have no dependencies
        fila: deque[str] = deque(
            nome for nome, grau in in_grau.items() if grau == 0
        )
        ordem: list[str] = []

        while fila:
            nome = fila.popleft()
            ordem.append(nome)
            for vizinho in grafo[nome]:
                in_grau[vizinho] -= 1
                if in_grau[vizinho] == 0:
                    fila.append(vizinho)

        # If not all modules are in the order, there's a cycle
        if len(ordem) != len(self._modulos):
            # Find the cycle
            em_ciclo = [
                nome for nome, grau in in_grau.items() if grau > 0
            ]
            raise CicloDetectadoError(em_ciclo)

        return ordem

    def executar(
        self,
        contexto: ContextoPipeline,
        ate_modulo: Optional[str] = None,
    ) -> ContextoPipeline:
        """Execute the pipeline in topological order.

        Args:
            contexto: The execution context
            ate_modulo: If specified, execute only up to and including this module

        Returns:
            The updated context with all results

        Raises:
            ModuloNaoEncontradoError: If ate_modulo is specified but not found
            CicloDetectadoError: If a cycle is detected
        """
        ordem = self.validar()

        # Handle partial execution
        if ate_modulo is not None:
            if ate_modulo not in self._modulos:
                raise ModuloNaoEncontradoError(
                    f"Módulo de parada não encontrado: {ate_modulo}"
                )
            idx = ordem.index(ate_modulo)
            ordem = ordem[: idx + 1]

        # Initialize pipeline registry
        self._registro = RegistroPipeline()
        self._registro.iniciar()

        # --- Supabase integration: start pipeline run ---
        integrador = None
        if contexto.repositorio is not None:
            try:
                from pemap.bd.integracao import IntegradorSupabase

                integrador = IntegradorSupabase(contexto.repositorio)
                integrador.iniciar_run(contexto)
            except Exception as e:
                contexto.adicionar_log(
                    "pipeline",
                    f"Aviso: Supabase indisponível ({e}), executando sem persistência",
                    "WARN",
                )

        contexto.adicionar_log(
            "pipeline",
            f"Executando pipeline com {len(ordem)} módulos: {', '.join(ordem)}",
        )

        # Execute modules in order
        for nome in ordem:
            modulo = self._modulos[nome]

            # Check if all dependencies succeeded
            deps_ok = True
            for dep in modulo.depende_de:
                resultado_dep = contexto.obter_resultado(dep)
                if resultado_dep is None or not resultado_dep.sucesso:
                    deps_ok = False
                    contexto.adicionar_log(
                        nome,
                        f"Pulando: dependência '{dep}' não concluída",
                        "WARN",
                    )
                    break

            if not deps_ok:
                resultado = ResultadoModulo(
                    sucesso=False,
                    erro=f"Dependência não satisfeita",
                )
                contexto.registrar_resultado(nome, resultado)
                self._registro.registrar_modulo(nome, StatusModulo__from_bool(False))
                # Persist skipped module to Supabase
                if integrador is not None:
                    integrador.persistir_modulo(contexto, nome, modulo, resultado)
                continue

            # Execute the module
            resultado = modulo._executar_com_tracking(contexto)
            contexto.registrar_resultado(nome, resultado)
            self._registro.registrar_modulo(nome, modulo.status)

            # --- Supabase integration: persist module results ---
            if integrador is not None:
                integrador.persistir_modulo(contexto, nome, modulo, resultado)

            # Stop on failure
            if not resultado.sucesso:
                contexto.adicionar_log(
                    "pipeline",
                    f"Pipeline interrompido: módulo '{nome}' falhou",
                    "ERROR",
                )
                break

        self._registro.finalizar()

        # --- Supabase integration: finalize pipeline run ---
        if integrador is not None:
            integrador.finalizar_run(contexto, self._registro)

        return contexto

    def executar_parcial(
        self,
        contexto: ContextoPipeline,
        ate_modulo: str,
    ) -> ContextoPipeline:
        """Execute the pipeline up to and including the specified module.

        Args:
            contexto: The execution context
            ate_modulo: Name of the last module to execute

        Returns:
            The updated context
        """
        return self.executar(contexto, ate_modulo=ate_modulo)

    def visualizar_dag(self) -> str:
        """Generate an ASCII representation of the DAG.

        Returns:
            ASCII art string showing module dependencies
        """
        ordem = self._ordem_topologica()
        linhas: list[str] = []
        linhas.append("Pipeline DAG (ordem topológica):")
        linhas.append("=" * 50)

        for i, nome in enumerate(ordem):
            modulo = self._modulos[nome]
            prefix = "  " if i > 0 else ""
            if modulo.depende_de:
                deps = ", ".join(modulo.depende_de)
                linhas.append(f"  [{i+1}] {nome} ← ({deps})")
            else:
                linhas.append(f"  [{i+1}] {nome} (raiz)")

        linhas.append("=" * 50)
        return "\n".join(linhas)

    @property
    def registro(self) -> RegistroPipeline:
        """The execution audit trail from the last run."""
        return self._registro

    def __len__(self) -> int:
        return len(self._modulos)

    def __repr__(self) -> str:
        return f"PipelineDAG(modulos={len(self._modulos)})"


def StatusModulo__from_bool(sucesso: bool):
    """Helper to get StatusModulo from success boolean."""
    from pemap.core.status import StatusModulo

    return StatusModulo.CONCLUIDO if sucesso else StatusModulo.FALHOU
