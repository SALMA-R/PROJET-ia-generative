"""Tests réels opt-in, séparés des vecteurs simulés ; aucun téléchargement."""

import math
import os
import tempfile
import unittest
from pathlib import Path

from maintidoc.multimodal.clip_encoder import ClipOptions, LocalClipEncoder


@unittest.skipUnless(os.environ.get("MAINTIDOC_TEST_CLIP") == "1", "CLIP réel non autorisé/activé")
class RealClipTest(unittest.TestCase):
    def test_sequential_text_and_image_dimensions(self):
        import pymupdf

        encoder = LocalClipEncoder(
            ClipOptions(enabled=True, device=os.getenv("MAINTIDOC_TEST_DEVICE", "cpu"))
        )
        text = encoder.encode_text(["Une mire rouge et bleue"])[0]
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "prepared.png"
            pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 64, 64), False)
            pix.clear_with(100)
            pix.save(path)
            image = encoder.encode_images([path])[0]
        for vector in (text, image):
            self.assertEqual(len(vector), 512)
            self.assertAlmostEqual(math.sqrt(sum(v * v for v in vector)), 1, places=4)
        # Aucune assertion de pertinence : une mire ne valide pas la recherche industrielle.


if __name__ == "__main__":
    unittest.main()
