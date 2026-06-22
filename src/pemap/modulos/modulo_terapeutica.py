"""
Pipeline module: Therapeutic Protocol.

Wraps the GerenciadorProtocolo to execute the 3-phase treatment protocol
within the PEMAP pipeline framework.
"""

from __future__ import annotations

from typing import Any

from pemap.core.contexto import ContextoPipeline, ResultadoModulo
from pemap.core.modulo_base import ModuloPEMAP
from pemap.modulos.gerenciador_protocolo import GerenciadorProtocolo
from pemap.modulos.acoplamento import AcoplamentoMorpheusVivarium


class ModuloTerapeutica(ModuloPEMAP):
    """Therapeutic protocol module: executes 3-phase treatment.

    Input: All simulation results + drug parameters
    Output: 3-phase protocol execution results + clinical recommendations
    """

    nome = "terapeutica"
    versao = "1.0.0"
    descricao = "Protocolo Terapêutico — 3 fases"
    depende_de: list[str] = ["genomica", "alphafold", "morpheus", "vivarium"]
    entrada_schema = {
        "morpheus": "dict",
        "vivarium": "dict",
        "genomica": "dict",
    }
    saida_schema = {
        "protocolo_resumo": "dict",
        "fase_01": "dict",
        "fase_02": "dict",
        "fase_03": "dict",
    }

    def __init__(self):
        super().__init__()
        self._gerenciador: GerenciadorProtocolo | None = None

    def inicializar(self, contexto: ContextoPipeline) -> None:
        """Initialize the therapeutic protocol manager."""
        self.log_evento("Inicializando gerenciador de protocolo terapêutico")
        self._gerenciador = GerenciadorProtocolo()

    def executar(self, contexto: ContextoPipeline) -> ResultadoModulo:
        """Execute the complete therapeutic protocol."""
        if self._gerenciador is None:
            return ResultadoModulo(
                sucesso=False,
                erro="Gerenciador de protocolo não inicializado",
            )

        # Get model instances from previous modules
        dados_morpheus = contexto.obter_dados("morpheus")
        dados_vivarium = contexto.obter_dados("vivarium")

        morpheus_model = dados_morpheus.get("modelo")
        vivarium_model = dados_vivarium.get("modelo")

        if morpheus_model is None or vivarium_model is None:
            return ResultadoModulo(
                sucesso=False,
                erro="Modelos de simulação não disponíveis",
            )

        # Set up coupling
        acoplamento = AcoplamentoMorpheusVivarium(morpheus_model, vivarium_model)

        # Register models with the protocol manager
        self._gerenciador.registrar_modelo("morpheus", morpheus_model)
        self._gerenciador.registrar_modelo("vivarium", vivarium_model)
        self._gerenciador.registrar_modelo("acoplamento", acoplamento)

        self.log_evento("Modelos registrados, executando protocolo")

        # Execute the protocol
        contexto = self._gerenciador.executar_protocolo(contexto)

        # Collect results
        resultados = {}
        for nome_fase, resultado in contexto.resultados.items():
            if isinstance(resultado, dict):
                resultados[nome_fase] = resultado

        self.log_evento(
            "Protocolo terapêutico concluído",
            {"n_fases": len(resultados)},
        )

        # Build clinical recommendation
        recomendacao = self._gerar_recomendacao(contexto, resultados)

        return ResultadoModulo(
            sucesso=True,
            dados={
                **resultados,
                "recomendacao_clinica": recomendacao,
            },
        )

    def _gerar_recomendacao(
        self, contexto: ContextoPipeline, resultados: dict[str, Any]
    ) -> dict[str, Any]:
        """Generate clinical recommendation based on protocol results."""
        perfil = contexto.perfil_paciente
        dados_genomica = contexto.obter_dados("genomica")

        recomendacao: dict[str, Any] = {
            "paciente_id": perfil.id if perfil else "desconhecido",
            "diagnostico": perfil.clinicos.diagnostico if perfil else "HGSOC",
        }

        # Phase recommendations
        fases_recomendadas: list[dict[str, Any]] = []

        fase01 = resultados.get("fase_01_desmascaramento", {})
        if fase01.get("ativada"):
            fases_recomendadas.append({
                "fase": "Fase 01: Desmascaramento Imune",
                "droga": "Avelumab (anti-PD-L1)",
                "duracao": "42 dias",
                "reducao_massa": fase01.get("reducao_percentual", 0.0),
            })

        fase02 = resultados.get("fase_02_destruicao", {})
        if fase02.get("ativada"):
            fases_recomendadas.append({
                "fase": "Fase 02: Destruição Estromal",
                "droga": "Defantinibe (FAK inibidor)",
                "duracao": "30 dias",
                "reducao_massa": fase02.get("reducao_percentual", 0.0),
            })

        fase03 = resultados.get("fase_03_incineracao", {})
        if fase03.get("ativada"):
            fases_recomendadas.append({
                "fase": "Fase 03: Incineração CSCs",
                "drogas": "Olaparibe + Adavosertibe + siRNA-Sox2",
                "duracao": "21 dias",
                "reducao_massa": fase03.get("reducao_percentual", 0.0),
            })

        recomendacao["fases"] = fases_recomendadas
        recomendacao["parp_sensibilidade"] = (
            dados_genomica.get("parp_sensibilidade", 1.0)
            if dados_genomica
            else 1.0
        )
        recomendacao["fase03_validada"] = (
            dados_genomica.get("fase03_validada", False)
            if dados_genomica
            else False
        )

        # Protocol summary
        resumo = resultados.get("protocolo_resumo", {})
        recomendacao["duracao_total_dias"] = resumo.get("duracao_total_dias", 0)

        return recomendacao
