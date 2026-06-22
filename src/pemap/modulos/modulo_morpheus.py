"""
Pipeline module: Morpheus (Mechanobiology).

Wraps the existing morpheus.py to run ECM rigidity simulation
within the PEMAP pipeline framework.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from pemap.core.contexto import ContextoPipeline, ResultadoModulo
from pemap.core.modulo_base import ModuloPEMAP


class ModuloMorpheus(ModuloPEMAP):
    """Morpheus module: ECM rigidity and CAF dynamics simulation.

    Input: Patient config + genomic calibrations
    Output: ECM simulation results (rigidity, CAFs, collagen, tumor mass)
    """

    nome = "morpheus"
    versao = "1.0.0"
    descricao = "Mecanobiologia (Morpheus) — rigidez da matriz ECM"
    depende_de: list[str] = ["genomica"]
    entrada_schema = {"config": "ConfiguracaoCamadas", "genomica": "dict"}
    saida_schema = {
        "rigidez_final": "float",
        "cafs_final": "float",
        "massa_tumoral_final": "float",
    }

    def __init__(self):
        super().__init__()
        self._modelo: Any = None

    def inicializar(self, contexto: ContextoPipeline) -> None:
        """Initialize the Morpheus model."""
        self.log_evento("Inicializando modelo Morpheus")

        try:
            project_root = Path(__file__).parent.parent.parent.parent
            if str(project_root) not in sys.path:
                sys.path.insert(0, str(project_root))
            sys.path.insert(0, str(project_root / "simulacao"))
            sys.path.insert(
                0,
                str(project_root / "simulacao" / "gemeo_digital" / "morpheus"),
            )

            from base_gemeo_digital import ConfiguradorGemeoDigital
            from morpheus import Morpheus

            config = ConfiguradorGemeoDigital()
            self._modelo = Morpheus(config)
            self._modelo.inicializar_estado()
            self.log_evento("Modelo Morpheus inicializado com sucesso")
        except Exception as e:
            self.log_evento(
                "Erro ao inicializar Morpheus (modo fallback)",
                {"erro": str(e)},
            )

    def executar(self, contexto: ContextoPipeline) -> ResultadoModulo:
        """Execute Morpheus simulation."""
        if self._modelo is None:
            return ResultadoModulo(
                sucesso=False,
                erro="Modelo Morpheus não inicializado",
            )

        # Get genomic calibration
        dados_genomica = contexto.obter_dados("genomica")

        # Apply PD-L1 to model (Morpheus doesn't use PD-L1 directly,
        # but we store it for coupling)
        if dados_genomica:
            self.log_evento(
                "Aplicando calibração genômica ao Morpheus",
                {"parp_sens": dados_genomica.get("parp_sensibilidade", 1.0)},
            )

        # Run baseline simulation (short warmup)
        passos = 100  # ~10 hours warmup
        self._modelo.evolucionar_rk45(n_passos=passos)

        resumo = self._modelo.obter_resumo_estado()

        self.log_evento("Simulação Morpheus concluída", resumo)

        return ResultadoModulo(
            sucesso=True,
            dados={
                "rigidez_final": float(resumo["rigidez_kpa"]),
                "cafs_final": float(resumo["cafs_mm2"]),
                "colageno_final": float(resumo["colageno_i_pct"]),
                "tgfb_final": float(resumo["tgfb_pg_ml"]),
                "massa_tumoral_final": float(resumo.get("massa_tumoral", 0.0)),
                "modelo": self._modelo,  # Pass model instance to terapeutica
            },
        )
