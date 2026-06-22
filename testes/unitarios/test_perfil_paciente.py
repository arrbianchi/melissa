"""
Unit tests for the PerfilPaciente system.

Tests Pydantic validation, Melissa profile creation, bridge conversion,
PARP sensitivity, and Phase 03 validation.
"""

import pytest
import json
import tempfile
from pathlib import Path

from pemap.paciente.perfil import (
    PerfilPaciente,
    DadosDemograficos,
    DadosGenomicos,
    DadosClinicos,
    TipoMutacaoTP53,
    StatusBRCA,
    StatusHRD,
    VarianteGenomica,
)
from pemap.paciente.melissa import criar_perfil_melissa
from pemap.paciente.bridge_genotipo import GenotipoBridge


class TestPerfilPacienteValidation:
    """Tests for Pydantic model validation."""

    def test_perfil_minimo(self):
        """A minimal profile with just an ID should be valid."""
        perfil = PerfilPaciente(id="teste-001")
        assert perfil.id == "teste-001"
        assert perfil.demograficos.idade == 0
        assert perfil.genomicos.tp53 == TipoMutacaoTP53.SEM_MUTACAO
        assert perfil.genomicos.brca1 == StatusBRCA.NEGATIVO

    def test_perfil_completo(self):
        """A complete profile with all fields should be valid."""
        perfil = PerfilPaciente(
            id="teste-002",
            demograficos=DadosDemograficos(
                nome="Paciente Teste",
                idade=55,
                sexo="F",
                peso_kg=70.0,
                altura_cm=165.0,
            ),
            genomicos=DadosGenomicos(
                tp53=TipoMutacaoTP53.MUTANTE_BIALÉLICO,
                tp53_mutacao="R248Q",
                brca1=StatusBRCA.POSITIVO,
                hrd_score=45.0,
                hrd_status=StatusHRD.POSITIVO,
            ),
            clinicos=DadosClinicos(
                diagnostico="HGSOC",
                estadiamento="IV",
            ),
        )
        assert perfil.demograficos.nome == "Paciente Teste"
        assert perfil.genomicos.brca1 == StatusBRCA.POSITIVO

    def test_perfil_sem_id_falha(self):
        """A profile without an ID should raise validation error."""
        with pytest.raises(Exception):
            PerfilPaciente()


class TestParpSensibilidade:
    """Tests for PARP sensitivity calculation."""

    def test_basal_sem_mutacoes(self):
        """No BRCA/HRD mutations → sensitivity 1.0x."""
        genomicos = DadosGenomicos()
        assert genomicos.parp_sensibilidade == 1.0

    def test_brca1_positivo(self):
        """BRCA1+ only → sensitivity 2.0x."""
        genomicos = DadosGenomicos(brca1=StatusBRCA.POSITIVO)
        assert genomicos.parp_sensibilidade == 2.0

    def test_brca2_positivo(self):
        """BRCA2+ only → sensitivity 1.5x."""
        genomicos = DadosGenomicos(brca2=StatusBRCA.POSITIVO)
        assert genomicos.parp_sensibilidade == 1.5

    def test_hrd_positivo(self):
        """HRD+ only → sensitivity 2.0x."""
        genomicos = DadosGenomicos(hrd_status=StatusHRD.POSITIVO)
        assert genomicos.parp_sensibilidade == 2.0

    def test_brca1_hrd_combinados(self):
        """BRCA1+ + HRD+ → sensitivity 4.0x."""
        genomicos = DadosGenomicos(
            brca1=StatusBRCA.POSITIVO,
            hrd_status=StatusHRD.POSITIVO,
        )
        assert genomicos.parp_sensibilidade == 4.0

    def test_brca1_brca2_hrd_todos(self):
        """BRCA1+ + BRCA2+ + HRD+ → sensitivity 6.0x."""
        genomicos = DadosGenomicos(
            brca1=StatusBRCA.POSITIVO,
            brca2=StatusBRCA.POSITIVO,
            hrd_status=StatusHRD.POSITIVO,
        )
        assert genomicos.parp_sensibilidade == 6.0


class TestPDL1Percentual:
    """Tests for PD-L1 expression calculation."""

    def test_tp53_sem_mutacao(self):
        """TP53 wildtype → PD-L1 = 5%."""
        genomicos = DadosGenomicos(tp53=TipoMutacaoTP53.SEM_MUTACAO)
        assert genomicos.pdl1_percentual == 5.0

    def test_tp53_bialelico(self):
        """TP53 biallelic → PD-L1 = 85%."""
        genomicos = DadosGenomicos(tp53=TipoMutacaoTP53.MUTANTE_BIALÉLICO)
        assert genomicos.pdl1_percentual == 85.0

    def test_tp53_heterozigoto(self):
        """TP53 heterozygous → PD-L1 = 50%."""
        genomicos = DadosGenomicos(tp53=TipoMutacaoTP53.MUTANTE_HETEROZIGOTO)
        assert genomicos.pdl1_percentual == 50.0


class TestFase03Validacao:
    """Tests for Phase 03 clinical validation."""

    def test_fase03_validada_brca1_hrd(self):
        """BRCA1+ AND HRD+ → Phase 03 validated."""
        perfil = PerfilPaciente(
            id="teste",
            genomicos=DadosGenomicos(
                brca1=StatusBRCA.POSITIVO,
                hrd_status=StatusHRD.POSITIVO,
            ),
        )
        assert perfil.fase03_validada is True

    def test_fase03_nao_validada_so_brca1(self):
        """BRCA1+ without HRD → Phase 03 NOT validated."""
        perfil = PerfilPaciente(
            id="teste",
            genomicos=DadosGenomicos(
                brca1=StatusBRCA.POSITIVO,
                hrd_status=StatusHRD.NEGATIVO,
            ),
        )
        assert perfil.fase03_validada is False

    def test_fase03_nao_validada_so_hrd(self):
        """HRD+ without BRCA1 → Phase 03 NOT validated."""
        perfil = PerfilPaciente(
            id="teste",
            genomicos=DadosGenomicos(
                brca1=StatusBRCA.NEGATIVO,
                hrd_status=StatusHRD.POSITIVO,
            ),
        )
        assert perfil.fase03_validada is False

    def test_fase03_nao_validada_sem_nada(self):
        """No BRCA/HRD → Phase 03 NOT validated."""
        perfil = PerfilPaciente(id="teste")
        assert perfil.fase03_validada is False


class TestMelissaProfile:
    """Tests for Melissa's patient profile factory."""

    def test_criar_perfil_melissa(self):
        """criar_perfil_melissa should return a valid PerfilPaciente."""
        perfil = criar_perfil_melissa()
        assert perfil.id == "MELISSA_001"
        assert perfil.demograficos.nome == "Melissa Caetano"
        assert perfil.demograficos.idade == 48

    def test_melissa_tp53(self):
        """Melissa should have TP53 R248Q biallelic mutation."""
        perfil = criar_perfil_melissa()
        assert perfil.genomicos.tp53 == TipoMutacaoTP53.MUTANTE_BIALÉLICO
        assert perfil.genomicos.tp53_mutacao == "R248Q"

    def test_melissa_brca1(self):
        """Melissa should be BRCA1 positive."""
        perfil = criar_perfil_melissa()
        assert perfil.genomicos.brca1 == StatusBRCA.POSITIVO

    def test_melissa_hrd(self):
        """Melissa should be HRD positive with score 12.0."""
        perfil = criar_perfil_melissa()
        assert perfil.genomicos.hrd_status == StatusHRD.POSITIVO
        assert perfil.genomicos.hrd_score == 12.0

    def test_melissa_fase03_validada(self):
        """Melissa should have Phase 03 validated (BRCA1+ AND HRD+)."""
        perfil = criar_perfil_melissa()
        assert perfil.fase03_validada is True

    def test_melissa_parp_sensibilidade(self):
        """Melissa should have PARP sensitivity 4.0x (BRCA1+ × HRD+)."""
        perfil = criar_perfil_melissa()
        assert perfil.parp_sensibilidade == 4.0

    def test_melissa_pdl1(self):
        """Melissa should have PD-L1 = 85% (TP53 biallelic)."""
        perfil = criar_perfil_melissa()
        assert perfil.pdl1_percentual == 85.0


class TestBridgeGenotipo:
    """Tests for the GenotipoBridge backward compatibility."""

    def test_bridge_cria_objeto(self):
        """Bridge should create a substitute object from PerfilPaciente."""
        perfil = criar_perfil_melissa()
        genotipo = GenotipoBridge.para_genotipo_melissa(perfil)

        assert genotipo is not None
        assert genotipo.paciente_id == "MELISSA_001"

    def test_bridge_brca1_status(self):
        """Bridge should preserve BRCA1 positive status."""
        perfil = criar_perfil_melissa()
        genotipo = GenotipoBridge.para_genotipo_melissa(perfil)

        assert genotipo.brca1_status == "mutante"

    def test_bridge_hrd(self):
        """Bridge should preserve HRD positive status."""
        perfil = criar_perfil_melissa()
        genotipo = GenotipoBridge.para_genotipo_melissa(perfil)

        assert genotipo.hrd_positivo is True
        assert genotipo.hrd_score == 12.0

    def test_bridge_tp53(self):
        """Bridge should preserve TP53 mutation status."""
        perfil = criar_perfil_melissa()
        genotipo = GenotipoBridge.para_genotipo_melissa(perfil)

        assert genotipo.tp53_status == "mutante_bialélico"

    def test_bridge_para_dict(self):
        """Bridge substitute should serialize to dict."""
        perfil = criar_perfil_melissa()
        genotipo = GenotipoBridge.para_genotipo_melissa(perfil)

        if hasattr(genotipo, "para_dict"):
            d = genotipo.para_dict()
            assert d["paciente_id"] == "MELISSA_001"
            assert d["BRCA1"]["status"] == "mutante"


class TestPerfilSerializacao:
    """Tests for profile serialization (YAML/JSON)."""

    def test_para_json_e_de_json(self, tmp_path):
        """Profile should survive JSON round-trip."""
        perfil = criar_perfil_melissa()
        caminho = tmp_path / "perfil.json"
        perfil.para_json(caminho)

        perfil2 = PerfilPaciente.de_json(caminho)
        assert perfil2.id == perfil.id
        assert perfil2.genomicos.brca1 == perfil.genomicos.brca1

    def test_para_yaml_e_de_yaml(self, tmp_path):
        """Profile should survive YAML round-trip."""
        perfil = criar_perfil_melissa()
        caminho = tmp_path / "perfil.yaml"
        perfil.para_yaml(caminho)

        perfil2 = PerfilPaciente.de_yaml(caminho)
        assert perfil2.id == perfil.id
        assert perfil2.genomicos.brca1 == perfil.genomicos.brca1
