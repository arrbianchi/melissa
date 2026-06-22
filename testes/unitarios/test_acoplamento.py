"""
Unit tests for the Morpheus↔Vivarium bidirectional coupling.

Tests TGF-β exchange, rigidity→CD8 infiltration, and tumor mass synchronization.
Uses mock objects to avoid importing the actual simulation models.
"""

import pytest
from unittest.mock import MagicMock

from pemap.modulos.acoplamento import AcoplamentoMorpheusVivarium


class MockModelo:
    """Mock model that mimics the Morpheus/Vivarium interface.

    Has an `estado` list and IDX_* constants that the coupling module expects.
    """

    def __init__(self, num_estados, indices):
        """
        Args:
            num_estados: Number of state variables
            indices: Dict mapping name → index (e.g., {"TGFB": 0, "RIGIDEZ": 1, ...})
        """
        self.estado = [0.0] * num_estados
        # Set IDX_* attributes
        for nome, idx in indices.items():
            setattr(self, f"IDX_{nome}", idx)

    def set_estado(self, nome, valor):
        """Set a state variable by name."""
        idx = getattr(self, f"IDX_{nome}")
        self.estado[idx] = valor

    def get_estado(self, nome):
        """Get a state variable by name."""
        idx = getattr(self, f"IDX_{nome}")
        return self.estado[idx]


def criar_morpheus_mock(
    tgfb=100.0,
    rigidez=15.0,
    massa_tumoral=50.0,
):
    """Create a mock Morpheus model with the expected state variables."""
    indices = {
        "TGFB": 0,
        "RIGIDEZ": 1,
        "MASSA_TUMORAL": 9,  # IDX_MASSA_TUMORAL = 9 in Morpheus
    }
    modelo = MockModelo(num_estados=10, indices=indices)
    modelo.set_estado("TGFB", tgfb)
    modelo.set_estado("RIGIDEZ", rigidez)
    modelo.set_estado("MASSA_TUMORAL", massa_tumoral)
    return modelo


def criar_vivarium_mock(
    tgfb=150.0,
    cd8=500.0,
    massa_tumoral=60.0,
):
    """Create a mock Vivarium model with the expected state variables."""
    indices = {
        "TGFB": 0,
        "CD8": 1,
        "MASSA_TUMORAL": 11,  # IDX_MASSA_TUMORAL = 11 in Vivarium
    }
    modelo = MockModelo(num_estados=12, indices=indices)
    modelo.set_estado("TGFB", tgfb)
    modelo.set_estado("CD8", cd8)
    modelo.set_estado("MASSA_TUMORAL", massa_tumoral)
    return modelo


class TestAcoplamentoTGFB:
    """Tests for TGF-β synchronization (Morpheus → Vivarium)."""

    def test_tgfb_sincronizado(self):
        """TGF-β from Morpheus should be synced to Vivarium (×1.5 scale)."""
        morpheus = criar_morpheus_mock(tgfb=100.0)
        vivarium = criar_vivarium_mock(tgfb=200.0)

        acoplamento = AcoplamentoMorpheusVivarium(morpheus, vivarium)
        acoplamento._sincronizar_tgfb()

        # Morpheus TGF-β = 100.0, Vivarium should get 100.0 * 1.5 = 150.0
        assert vivarium.get_estado("TGFB") == pytest.approx(150.0)

    def test_tgfb_morpheus_nao_alterado(self):
        """Morpheus TGF-β should not change during sync."""
        morpheus = criar_morpheus_mock(tgfb=80.0)
        vivarium = criar_vivarium_mock(tgfb=200.0)

        acoplamento = AcoplamentoMorpheusVivarium(morpheus, vivarium)
        acoplamento._sincronizar_tgfb()

        assert morpheus.get_estado("TGFB") == pytest.approx(80.0)


class TestAcoplamentoRigidezCD8:
    """Tests for rigidity → CD8 infiltration coupling."""

    def test_rigidez_alta_reduz_cd8(self):
        """High rigidity should reduce CD8 infiltration."""
        morpheus = criar_morpheus_mock(rigidez=25.0)  # High rigidity
        vivarium = criar_vivarium_mock(cd8=500.0)

        acoplamento = AcoplamentoMorpheusVivarium(morpheus, vivarium)
        acoplamento._acoplar_rigidez_cd8()

        # CD8 should be reduced (but not below 0.3 * 500 = 150)
        cd8_final = vivarium.get_estado("CD8")
        assert cd8_final < 500.0

    def test_rigidez_baixa_preserva_cd8(self):
        """Low rigidity (near 1.0) should preserve most CD8."""
        morpheus = criar_morpheus_mock(rigidez=1.0)  # Normal rigidity
        vivarium = criar_vivarium_mock(cd8=500.0)

        acoplamento = AcoplamentoMorpheusVivarium(morpheus, vivarium)
        acoplamento._acoplar_rigidez_cd8()

        # At rigidez=1.0, factor = max(0.3, 1.0 - 0/30) = 1.0
        # CD8 should be approximately preserved (weighted average)
        cd8_final = vivarium.get_estado("CD8")
        assert cd8_final == pytest.approx(500.0, rel=0.1)

    def test_rigidez_extrema_fator_minimo(self):
        """Extreme rigidity should apply minimum 0.3 factor."""
        morpheus = criar_morpheus_mock(rigidez=100.0)  # Very high
        vivarium = criar_vivarium_mock(cd8=500.0)

        acoplamento = AcoplamentoMorpheusVivarium(morpheus, vivarium)
        acoplamento._acoplar_rigidez_cd8()

        # Factor should be max(0.3, ...) = 0.3
        # CD8 = 0.7 * 500 + 0.3 * (500 * 0.3) = 350 + 45 = 395
        cd8_final = vivarium.get_estado("CD8")
        assert cd8_final < 500.0
        assert cd8_final > 0  # Should not be zero


class TestAcoplamentoMassaTumoral:
    """Tests for tumor mass synchronization."""

    def test_massa_tumoral_sincronizada(self):
        """Tumor mass should be averaged between both models."""
        morpheus = criar_morpheus_mock(massa_tumoral=40.0)
        vivarium = criar_vivarium_mock(massa_tumoral=60.0)

        acoplamento = AcoplamentoMorpheusVivarium(morpheus, vivarium)
        acoplamento._sincronizar_massa_tumoral()

        massa_media = (40.0 + 60.0) / 2.0
        assert morpheus.get_estado("MASSA_TUMORAL") == pytest.approx(massa_media)
        assert vivarium.get_estado("MASSA_TUMORAL") == pytest.approx(massa_media)

    def test_massa_tumoral_igual_permanece(self):
        """If both models have the same mass, it should remain unchanged."""
        morpheus = criar_morpheus_mock(massa_tumoral=50.0)
        vivarium = criar_vivarium_mock(massa_tumoral=50.0)

        acoplamento = AcoplamentoMorpheusVivarium(morpheus, vivarium)
        acoplamento._sincronizar_massa_tumoral()

        assert morpheus.get_estado("MASSA_TUMORAL") == pytest.approx(50.0)
        assert vivarium.get_estado("MASSA_TUMORAL") == pytest.approx(50.0)


class TestAcoplamentoCompleto:
    """Tests for the full coupling step."""

    def test_acoplar_passo_executa_todos(self):
        """acoplar_passo should execute all three coupling operations."""
        morpheus = criar_morpheus_mock(tgfb=100.0, rigidez=15.0, massa_tumoral=40.0)
        vivarium = criar_vivarium_mock(tgfb=200.0, cd8=500.0, massa_tumoral=60.0)

        acoplamento = AcoplamentoMorpheusVivarium(morpheus, vivarium)
        acoplamento.acoplar_passo()

        # TGF-β synced
        assert vivarium.get_estado("TGFB") == pytest.approx(150.0)
        # CD8 reduced
        assert vivarium.get_estado("CD8") < 500.0
        # Massa tumoral averaged
        massa_media = (40.0 + 60.0) / 2.0
        assert morpheus.get_estado("MASSA_TUMORAL") == pytest.approx(massa_media)

    def test_obter_estado_acoplamento(self):
        """obter_estado_acoplamento should return current coupling state."""
        morpheus = criar_morpheus_mock(tgfb=100.0, rigidez=15.0, massa_tumoral=40.0)
        vivarium = criar_vivarium_mock(tgfb=200.0, cd8=500.0, massa_tumoral=60.0)

        acoplamento = AcoplamentoMorpheusVivarium(morpheus, vivarium)
        estado = acoplamento.obter_estado_acoplamento()

        assert "tgfb_morpheus" in estado
        assert "tgfb_vivarium" in estado
        assert "rigidez" in estado
        assert "cd8" in estado
        assert "massa_tumoral" in estado
        assert estado["tgfb_morpheus"] == pytest.approx(100.0)
        assert estado["rigidez"] == pytest.approx(15.0)
