"""Core infrastructure: module interface, pipeline DAG, configuration."""

from pemap.core.modulo_base import ModuloPEMAP, ResultadoModulo
from pemap.core.contexto import ContextoPipeline
from pemap.core.status import StatusModulo
from pemap.core.pipeline import PipelineDAG, CicloDetectadoError
from pemap.core.configuracao import ConfiguracaoCamadas
from pemap.core.registro_pipeline import RegistroPipeline

__all__ = [
    "ModuloPEMAP",
    "ResultadoModulo",
    "ContextoPipeline",
    "StatusModulo",
    "PipelineDAG",
    "CicloDetectadoError",
    "ConfiguracaoCamadas",
    "RegistroPipeline",
]
