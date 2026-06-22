"""
Bidirectional coupling between Morpheus and Vivarium models.

Previously, both models evolved independently. This module exchanges state
variables between them after each RK45 step:
    1. TGF-β: Morpheus produces → Vivarium consumes
    2. Rigidity → CD8 infiltration: stiffer matrix → less CD8
    3. Tumor mass synchronization
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any


class AcoplamentoMorpheusVivarium:
    """Bidirectional coupling between Morpheus and Vivarium models.

    Called after each RK45 integration step to exchange state variables
    that the two models share but compute independently.
    """

    def __init__(self, morpheus: Any, vivarium: Any):
        """
        Args:
            morpheus: Morpheus model instance
            vivarium: Vivarium model instance
        """
        self.morpheus = morpheus
        self.vivarium = vivarium

    def acoplar_passo(self) -> None:
        """Exchange state variables between Morpheus and Vivarium.

        Should be called after each RK45 step (or at regular intervals).
        """
        self._sincronizar_tgfb()
        self._acoplar_rigidez_cd8()
        self._sincronizar_massa_tumoral()

    def _sincronizar_tgfb(self) -> None:
        """TGF-β: Morpheus (CAFs produce) → Vivarium (microenvironment).

        Morpheus's TGF-β is produced by CAFs in the ECM.
        Vivarium's TGF-β is an immunosuppressive cytokine.
        We sync Morpheus → Vivarium (Morpheus is the producer).
        """
        # Morpheus TGF-β (pg/mL) — typically 50-150 range
        tgfb_morpheus = self.morpheus.estado[self.morpheus.IDX_TGFB]

        # Vivarium TGF-β (pg/mL) — typically 100-200 range
        # Scale Morpheus TGF-β to Vivarium range (factor ~1.5)
        tgfb_sincronizado = tgfb_morpheus * 1.5
        self.vivarium.estado[self.vivarium.IDX_TGFB] = tgfb_sincronizado

    def _acoplar_rigidez_cd8(self) -> None:
        """Rigidity → CD8 infiltration: stiffer matrix → less CD8.

        Physical barrier: high ECM rigidity prevents T-cell infiltration.
        Factor: max(0.3, 1.0 - (rigidez - 1.0) / 30.0)
        """
        rigidez = self.morpheus.estado[self.morpheus.IDX_RIGIDEZ]

        # Calculate infiltration factor (0.3 to 1.0)
        # At rigidez=1.0 kPa (normal): factor=1.0 (full infiltration)
        # At rigidez=25.0 kPa (tumor): factor=0.3 (70% reduction)
        fator_infiltracao = max(0.3, 1.0 - (rigidez - 1.0) / 30.0)

        # Apply to CD8 (modulate, don't overwrite)
        cd8_atual = self.vivarium.estado[self.vivarium.IDX_CD8]
        # Use a weighted average to avoid sudden jumps
        cd8_esperado = cd8_atual * fator_infiltracao
        # Smooth transition (70% current, 30% expected)
        self.vivarium.estado[self.vivarium.IDX_CD8] = (
            0.7 * cd8_atual + 0.3 * cd8_esperado
        )

    def _sincronizar_massa_tumoral(self) -> None:
        """Synchronize tumor mass between both models.

        Both models now have a tumor mass state variable.
        We average them to keep them consistent.
        """
        massa_morpheus = self.morpheus.estado[self.morpheus.IDX_MASSA_TUMORAL]
        massa_vivarium = self.vivarium.estado[self.vivarium.IDX_MASSA_TUMORAL]

        # Average and apply to both
        massa_media = (massa_morpheus + massa_vivarium) / 2.0
        self.morpheus.estado[self.morpheus.IDX_MASSA_TUMORAL] = massa_media
        self.vivarium.estado[self.vivarium.IDX_MASSA_TUMORAL] = massa_media

    def obter_estado_acoplamento(self) -> dict[str, float]:
        """Return current coupling state for logging."""
        return {
            "tgfb_morpheus": float(self.morpheus.estado[self.morpheus.IDX_TGFB]),
            "tgfb_vivarium": float(self.vivarium.estado[self.vivarium.IDX_TGFB]),
            "rigidez": float(self.morpheus.estado[self.morpheus.IDX_RIGIDEZ]),
            "cd8": float(self.vivarium.estado[self.vivarium.IDX_CD8]),
            "massa_tumoral": float(self.morpheus.estado[self.morpheus.IDX_MASSA_TUMORAL]),
        }
