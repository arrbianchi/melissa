"""
Pipeline module: Vivarium (Tumor Microenvironment).

Wraps the existing vivarium.py to run tumor microenvironment simulation
within the PEMAP pipeline framework.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from pemap.core.contexto import ContextoPipeline, ResultadoModulo
from pemap.core.modulo_base import ModuloPEMAP


class ModuloVivarium(ModuloPEMAP):
    """Vivarium module: tumor microenvironment simulation.

    Input: Patient config + genomic calibrations + Morpheus coupling
    Output: Microenvironment results (PD-L1, CD8, tumor mass, etc.)
    """

    nome = "vivarium"
    versao = "1.0.0"
    descricao = "Microambiente Tumoral (Vivarium)"
    depende_de: list[str] = ["genomica", "morpheus"]
    entrada_schema = {"config": "ConfiguracaoCamadas", "genomica": "dict"}
    saida_schema = {
        "pdl1_final": "float",
        "cd8_final": "float",
        "massa_tumoral_final": "float",
    }

    def __init__(self):
        super().__init__()
        self._modelo: Any = None

    def inicializar(self, contexto: ContextoPipeline) -> None:
        """Initialize the Vivarium model."""
        self.log_evento("Inicializando modelo Vivarium")

        try:
            project_root = Path(__file__).parent.parent.parent.parent
            if str(project_root) not in sys.path:
                sys.path.insert(0, str(project_root))
            sys.path.insert(0, str(project_root / "simulacao"))
            sys.path.insert(
                0,
                str(project_root / "simulacao" / "gemeo_digital" / "vivarium"),
            )

            from base_gemeo_digital import ConfiguradorGemeoDigital
            from vivarium import Vivarium

            config = ConfiguradorGemeoDigital()
            self._modelo = Vivarium(config)
            self._modelo.inicializar_estado()

            # Apply genomic calibration (PD-L1, PARP sensitivity)
            dados_genomica = contexto.obter_dados("genomica")
            if dados_genomica:
                pdl1 = dados_genomica.get("pdl1_percentual", 85.0)
                self._modelo.estado[self._modelo.IDX_PDL1] = pdl1
                self._modelo.parp_sensibilidade = dados_genomica.get(
                    "parp_sensibilidade", 1.0
                )

            self.log_evento("Modelo Vivarium inicializado com sucesso")
        except Exception as e:
            self.log_evento(
                "Erro ao inicializar Vivarium (modo fallback)",
                {"erro": str(e)},
            )

    def executar(self, contexto: ContextoPipeline) -> ResultadoModulo:
        """Execute Vivarium simulation."""
        if self._modelo is None:
            return ResultadoModulo(
                sucesso=False,
                erro="Modelo Vivarium não inicializado",
            )

        # Run baseline simulation (short warmup)
        passos = 100  # ~10 hours warmup
        self._modelo.evolucionar_rk45(n_passos=passos)

        resumo = self._modelo.obter_resumo_estado()

        self.log_evento("Simulação Vivarium concluída", resumo)

        return ResultadoModulo(
            sucesso=True,
            dados={
                "pdl1_final": float(resumo["pdl1_pct"]),
                "cd8_final": float(resumo["cd8_mm2"]),
                "tregs_final": float(resumo["tregs_mm2"]),
                "ph_final": float(resumo["ph"]),
                "massa_tumoral_final": float(resumo.get("massa_tumoral", 0.0)),
                "modelo": self._modelo,  # Pass model instance to terapeutica
            },
        )
