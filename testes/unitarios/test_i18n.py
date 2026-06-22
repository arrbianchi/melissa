"""
Unit tests for the multilingual i18n system.

Tests that all catalogs load, all keys are present in all languages,
format arguments work, and fallback behavior is correct.
"""

import pytest
import yaml
from pathlib import Path

from pemap.i18n.tradutor import Tradutor


class TestCatalogLoading:
    """Tests for catalog loading."""

    def test_carregar_catalogo_pt(self):
        """Portuguese catalog should load successfully."""
        t = Tradutor("pt")
        assert t.idioma == "pt"
        assert isinstance(t._catalogo, dict)
        assert len(t._catalogo) > 0

    def test_carregar_catalogo_en(self):
        """English catalog should load successfully."""
        t = Tradutor("en")
        assert t.idioma == "en"
        assert isinstance(t._catalogo, dict)
        assert len(t._catalogo) > 0

    def test_carregar_catalogo_es(self):
        """Spanish catalog should load successfully."""
        t = Tradutor("es")
        assert t.idioma == "es"
        assert isinstance(t._catalogo, dict)
        assert len(t._catalogo) > 0

    def test_idioma_nao_suportado(self):
        """Unsupported language should raise ValueError."""
        with pytest.raises(ValueError, match="não suportado"):
            Tradutor("fr")

    def test_idiomas_disponiveis(self):
        """Should return list of supported languages."""
        idiomas = Tradutor.idiomas_disponiveis()
        assert "pt" in idiomas
        assert "en" in idiomas
        assert "es" in idiomas


class TestKeyConsistency:
    """Tests that all keys are present in all languages."""

    @staticmethod
    def _achatar_chaves(d, prefixo=""):
        """Flatten a nested dict into dotted keys."""
        chaves = set()
        for k, v in d.items():
            chave_completa = f"{prefixo}.{k}" if prefixo else k
            if isinstance(v, dict):
                chaves.update(TestKeyConsistency._achatar_chaves(v, chave_completa))
            else:
                chaves.add(chave_completa)
        return chaves

    def test_chaves_consistentes_pt_en(self):
        """Portuguese and English catalogs should have the same keys."""
        t_pt = Tradutor("pt")
        t_en = Tradutor("en")

        chaves_pt = self._achatar_chaves(t_pt._catalogo)
        chaves_en = self._achatar_chaves(t_en._catalogo)

        missing_in_en = chaves_pt - chaves_en
        missing_in_pt = chaves_en - chaves_pt

        assert not missing_in_en, f"Keys missing in English: {missing_in_en}"
        assert not missing_in_pt, f"Keys missing in Portuguese: {missing_in_pt}"

    def test_chaves_consistentes_pt_es(self):
        """Portuguese and Spanish catalogs should have the same keys."""
        t_pt = Tradutor("pt")
        t_es = Tradutor("es")

        chaves_pt = self._achatar_chaves(t_pt._catalogo)
        chaves_es = self._achatar_chaves(t_es._catalogo)

        missing_in_es = chaves_pt - chaves_es
        missing_in_pt = chaves_es - chaves_pt

        assert not missing_in_es, f"Keys missing in Spanish: {missing_in_es}"
        assert not missing_in_pt, f"Keys missing in Portuguese: {missing_in_pt}"

    def test_chaves_consistentes_en_es(self):
        """English and Spanish catalogs should have the same keys."""
        t_en = Tradutor("en")
        t_es = Tradutor("es")

        chaves_en = self._achatar_chaves(t_en._catalogo)
        chaves_es = self._achatar_chaves(t_es._catalogo)

        missing_in_es = chaves_en - chaves_es
        missing_in_en = chaves_es - chaves_en

        assert not missing_in_es, f"Keys missing in Spanish: {missing_in_es}"
        assert not missing_in_en, f"Keys missing in English: {missing_in_en}"


class TestTranslation:
    """Tests for the translation function."""

    def test_traducao_simples_pt(self):
        """Simple translation should return the correct string."""
        t = Tradutor("pt")
        assert t.t("pipeline.iniciando") == "Iniciando pipeline PEMAP..."

    def test_traducao_simples_en(self):
        """Simple translation should return the correct English string."""
        t = Tradutor("en")
        assert t.t("pipeline.iniciando") == "Starting PEMAP pipeline..."

    def test_traducao_simples_es(self):
        """Simple translation should return the correct Spanish string."""
        t = Tradutor("es")
        assert t.t("pipeline.iniciando") == "Iniciando pipeline PEMAP..."

    def test_traducao_com_argumentos(self):
        """Translation with format arguments should substitute correctly."""
        t = Tradutor("pt")
        resultado = t.t("pipeline.modulo_concluido", modulo="genomica", tempo=1.5)
        assert "genomica" in resultado
        assert "1.5" in resultado

    def test_chave_inexistente(self):
        """Non-existent key should return the key itself."""
        t = Tradutor("pt")
        assert t.t("chave.inexistente") == "chave.inexistente"

    def test_traducao_modulos(self):
        """Module names should be translated."""
        t_pt = Tradutor("pt")
        t_en = Tradutor("en")

        assert "Genômica" in t_pt.t("modulos.genomica")
        assert "Genomics" in t_en.t("modulos.genomica")

    def test_traducao_fases(self):
        """Phase names should be translated."""
        t_pt = Tradutor("pt")
        t_en = Tradutor("en")

        assert "Fase 01" in t_pt.t("fases.fase_01.nome")
        assert "Phase 01" in t_en.t("fases.fase_01.nome")

    def test_traducao_relatorio(self):
        """Report labels should be translated."""
        t = Tradutor("pt")
        assert t.t("relatorio.titulo") == "Relatório de Análise Oncológica - PEMAP"

    def test_traducao_cli(self):
        """CLI messages should be translated."""
        t = Tradutor("pt")
        resultado = t.t("cli.erro_paciente_nao_encontrado", caminho="/tmp/test.yaml")
        assert "/tmp/test.yaml" in resultado

    def test_traducao_status_lmo(self):
        """LMO status labels should be translated."""
        t_pt = Tradutor("pt")
        t_en = Tradutor("en")

        assert t_pt.t("status_lmo.completude") == "completude"
        assert t_en.t("status_lmo.completude") == "complete"


class TestFallback:
    """Tests for fallback behavior."""

    def test_fallback_para_portugues(self):
        """If a language catalog is missing, should fall back to Portuguese."""
        # This tests the internal fallback mechanism
        # The Tradutor class falls back to pt.yaml if the requested language file doesn't exist
        t = Tradutor("pt")
        # Manually test the fallback path
        caminho_inexistente = t.CATALOGOS_DIR / "xx.yaml"
        assert not caminho_inexistente.exists()

        # The _carregar_catalogo method should fall back to pt.yaml
        catalogo = t._carregar_catalogo("xx")
        assert isinstance(catalogo, dict)
        assert len(catalogo) > 0  # Loaded from pt.yaml
