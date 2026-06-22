"""
PEMAP - Perfil Epigenético e Molecular Avançado
=================================================

Modular computational oncology pipeline for HGSOC clinical decision support.

Architecture:
    core/       - Module interface, pipeline DAG, configuration
    paciente/   - Generic patient profile system
    modulos/    - PEMAP pipeline module implementations
    lmo/        - Léxico Modular de Observação (observability)
    cli/        - Clinical decision support CLI
    i18n/       - Multilingual support (pt/en/es)
"""

__version__ = "0.1.0"
__author__ = "PEMAP Team"
