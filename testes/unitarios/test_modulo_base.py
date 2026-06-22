"""
Unit tests for the ModuloPEMAP abstract base class.

Tests lifecycle, status transitions, LMO logging, and execution tracking.
"""

import pytest
from unittest.mock import MagicMock

from pemap.core.modulo_base import ModuloPEMAP
from pemap.core.contexto import ContextoPipeline, ResultadoModulo
from pemap.core.status import StatusModulo


class ModuloDummy(ModuloPEMAP):
    """Dummy module for testing the base class lifecycle."""

    nome = "dummy"
    versao = "1.0.0"
    descricao = "Dummy module for tests"

    def __init__(self, deve_falhar=False):
        super().__init__()
        self._deve_falhar = deve_falhar
        self.inicializado = False

    def inicializar(self, contexto):
        self.inicializado = True
        contexto.adicionar_log(self.nome, "Dummy inicializado")

    def executar(self, contexto):
        if self._deve_falhar:
            return ResultadoModulo(sucesso=False, erro="Erro simulado")
        return ResultadoModulo(
            sucesso=True,
            dados={"valor": 42, "mensagem": "executado com sucesso"},
        )


class ModuloComExcecao(ModuloPEMAP):
    """Module that raises an exception during execution."""

    nome = "modulo_excecao"

    def inicializar(self, contexto):
        pass

    def executar(self, contexto):
        raise RuntimeError("Erro de runtime simulado")


class TestModuloPEMAPLifecycle:
    """Tests for the module lifecycle and status transitions."""

    def test_modulo_inicia_pendente(self):
        """Module should start in PENDENTE status."""
        modulo = ModuloDummy()
        assert modulo.status == StatusModulo.PENDENTE

    def test_modulo_inicializar(self):
        """Module should transition to INICIALIZANDO then EXECUTANDO."""
        modulo = ModuloDummy()
        contexto = ContextoPipeline()

        resultado = modulo._executar_com_tracking(contexto)

        assert modulo.inicializado is True
        assert modulo.status == StatusModulo.CONCLUIDO
        assert resultado.sucesso is True

    def test_modulo_transicao_status(self):
        """Status should go PENDENTE → INICIALIZANDO → EXECUTANDO → CONCLUIDO."""
        modulo = ModuloDummy()
        contexto = ContextoPipeline()

        # Before execution
        assert modulo.status == StatusModulo.PENDENTE

        # After execution
        modulo._executar_com_tracking(contexto)
        assert modulo.status == StatusModulo.CONCLUIDO

    def test_modulo_falha(self):
        """Module should transition to FALHOU when executar returns failure."""
        modulo = ModuloDummy(deve_falhar=True)
        contexto = ContextoPipeline()

        resultado = modulo._executar_com_tracking(contexto)

        assert modulo.status == StatusModulo.FALHOU
        assert resultado.sucesso is False
        assert resultado.erro == "Erro simulado"

    def test_modulo_excecao(self):
        """Module should handle exceptions and set FALHOU status."""
        modulo = ModuloComExcecao()
        contexto = ContextoPipeline()

        resultado = modulo._executar_com_tracking(contexto)

        assert modulo.status == StatusModulo.FALHOU
        assert resultado.sucesso is False
        assert "Erro de runtime simulado" in resultado.erro


class TestModuloPEMAPLMO:
    """Tests for LMO observability integration."""

    def test_lmo_criado(self):
        """Each module should have an LMO record."""
        modulo = ModuloDummy()
        assert modulo.lmo is not None
        assert modulo.lmo.modulo == "dummy"

    def test_lmo_fase_inicial(self):
        """LMO should start in 'início' phase."""
        modulo = ModuloDummy()
        assert modulo.lmo.fase == "início"

    def test_lmo_fase_completude(self):
        """LMO should reach 'completude' after successful execution."""
        modulo = ModuloDummy()
        contexto = ContextoPipeline()

        modulo._executar_com_tracking(contexto)

        assert modulo.lmo.fase == "completude"

    def test_lmo_eventos_registrados(self):
        """LMO should have events logged during execution."""
        modulo = ModuloDummy()
        contexto = ContextoPipeline()

        modulo._executar_com_tracking(contexto)

        assert len(modulo.lmo.eventos) >= 2
        assert any("Inicializando" in e.descricao for e in modulo.lmo.eventos)
        assert any("concluído" in e.descricao for e in modulo.lmo.eventos)

    def test_log_evento_manual(self):
        """log_evento should add events to the LMO record."""
        modulo = ModuloDummy()
        modulo.log_evento("Evento de teste", {"chave": "valor"})

        assert len(modulo.lmo.eventos) == 1
        assert modulo.lmo.eventos[0].descricao == "Evento de teste"
        assert modulo.lmo.eventos[0].dados == {"chave": "valor"}

    def test_registrar_bifurcacao(self):
        """registrar_bifurcacao should add a bifurcation to the LMO record."""
        modulo = ModuloDummy()
        modulo.registrar_bifurcacao(
            ponto="BRCA1+ → HRD+",
            anterior="BRCA1 wildtype",
            nova="BRCA1 mutante",
            impacto="PARP sensitivity 2.0x → 4.0x",
        )

        assert len(modulo.lmo.bifurcacoes) == 1
        bif = modulo.lmo.bifurcacoes[0]
        assert bif.ponto == "BRCA1+ → HRD+"
        assert bif.impacto == "PARP sensitivity 2.0x → 4.0x"


class TestModuloPEMAPTiming:
    """Tests for execution timing."""

    def test_tempo_execucao_zero_antes(self):
        """Execution time should be 0 before execution."""
        modulo = ModuloDummy()
        assert modulo.tempo_execucao_s == 0.0

    def test_tempo_execucao_positivo_depois(self):
        """Execution time should be positive after execution."""
        modulo = ModuloDummy()
        contexto = ContextoPipeline()

        modulo._executar_com_tracking(contexto)

        assert modulo.tempo_execucao_s > 0.0
