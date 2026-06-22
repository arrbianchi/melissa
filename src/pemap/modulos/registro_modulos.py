"""
Module registry for the PEMAP pipeline.

Provides a factory function that creates and wires all pipeline modules
with their dependencies.
"""

from __future__ import annotations

from pemap.core.modulo_base import ModuloPEMAP
from pemap.modulos.modulo_genomica import ModuloGenomica
from pemap.modulos.modulo_alphafold import ModuloAlphaFold
from pemap.modulos.modulo_morpheus import ModuloMorpheus
from pemap.modulos.modulo_vivarium import ModuloVivarium
from pemap.modulos.modulo_terapeutica import ModuloTerapeutica


def registrar_todos_modulos() -> list[ModuloPEMAP]:
    """Create and return all PEMAP pipeline modules with dependencies wired.

    Module dependency graph:
        genomica (root)
        alphafold (root)
        morpheus ← genomica
        vivarium ← genomica, morpheus
        terapeutica ← genomica, alphafold, morpheus, vivarium

    Returns:
        List of module instances ready to register in PipelineDAG
    """
    return [
        ModuloGenomica(),
        ModuloAlphaFold(),
        ModuloMorpheus(),
        ModuloVivarium(),
        ModuloTerapeutica(),
    ]


def criar_pipeline_padrao():
    """Create a PipelineDAG with all modules registered.

    Returns:
        PipelineDAG instance with all modules registered and validated
    """
    from pemap.core.pipeline import PipelineDAG

    pipeline = PipelineDAG()
    for modulo in registrar_todos_modulos():
        pipeline.registrar_modulo(modulo)

    return pipeline
