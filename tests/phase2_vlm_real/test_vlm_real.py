"""Test réel séparé et ignoré par défaut ; aucune acquisition automatique."""

import base64
import io
import os
import unittest

from maintidoc.multimodal.vlm import LocalVisionLanguageModel, VLMOptions
from maintidoc.multimodal.vlm_models import AnalysisInput


@unittest.skipUnless(os.environ.get("MAINTIDOC_TEST_VLM") == "1", "VLM réel non autorisé/activé")
class RealVLMTest(unittest.TestCase):
    def test_structured_abstention_on_synthetic_blank(self):
        from PIL import Image

        buffer = io.BytesIO()
        Image.new("RGB", (64, 64), "white").save(buffer, format="PNG")
        model = LocalVisionLanguageModel(
            VLMOptions(
                enabled=True,
                profile=os.getenv("MAINTIDOC_TEST_VLM_PROFILE", "light"),
                device=os.getenv("MAINTIDOC_TEST_DEVICE", "cpu"),
            )
        )
        try:
            result = model.propose(
                AnalysisInput(
                    question="Décris les limites de cette image sans identifier un équipement.",
                    photo_id="SYNTHETIC-BLANK-TEST",
                    photo_png_b64=base64.b64encode(buffer.getvalue()).decode("ascii"),
                    contexts=[],
                )
            )
            self.assertNotEqual(result.status, "answer")
        finally:
            model.unload()
        # Ce test futur ne validera pas la qualité sur des photos industrielles.


if __name__ == "__main__":
    unittest.main()
