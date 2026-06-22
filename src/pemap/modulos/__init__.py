"""PEMAP pipeline module implementations."""

from pemap.modulos.modulo_genomica import ModuloGenomica
from pemap.modulos.modulo_alphafold import ModuloAlphaFold
from pemap.modulos.modulo_morpheus import ModuloMorpheus
from pemap.modulos.modulo_vivarium import ModuloVivarium
from pemap.modulos.modulo_terapeutica import ModuloTerapeutica
from pemap.modulos.acoplamento import AcoplamentoMorpheusVivarium
from pemap.modulos.fase_terapeutica import (
    FaseTerapeutica,
    Fase01Desmascaramento,
    Fase02Destruicao,
    Fase03Incineracao,
)
from pemap.modulos.gerenciador_protocolo import GerenciadorProtocolo
from pemap.modulos.registro_modulos import registrar_todos_modulos

__all__ = [
    "ModuloGenomica",
    "ModuloAlphaFold",
    "ModuloMorpheus",
    "ModuloVivarium",
    "ModuloTerapeutica",
    "AcoplamentoMorpheusVivarium",
    "FaseTerapeutica",
    "Fase01Desmascaramento",
    "Fase02Destruicao",
    "Fase03Incineracao",
    "GerenciadorProtocolo",
    "registrar_todos_modulos",
]
