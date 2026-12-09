"""PDF construit uniquement pour tester des objets visuels connus, hors corpus V1."""

import pymupdf


def visual_pdf(rotation=0, ambiguous_caption=False):
    with pymupdf.open() as doc:
        page = doc.new_page(width=420, height=520)
        page.insert_text((25, 25), "SYNTHETIC TEST FIXTURE - NOT AN INDUSTRIAL MANUAL")
        pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 120, 80), False)
        pix.clear_with(0)
        pix.set_rect(pymupdf.IRect(0, 0, 60, 80), (210, 60, 30))
        pix.set_rect(pymupdf.IRect(60, 0, 120, 80), (30, 90, 210))
        image = pix.tobytes("png")
        page.insert_image(pymupdf.Rect(40, 60, 220, 180), stream=image)
        page.insert_text((40, 200), "Figure 1 - Mire de test bicolore")
        if ambiguous_caption:
            page.insert_text((40, 218), "Figure 2 - Autre legende proche")
        page.draw_rect(pymupdf.Rect(40, 300, 220, 380), color=(0, 0.4, 0.2), width=2)
        page.draw_line((40, 300), (220, 380), color=(0, 0.4, 0.2), width=2)
        page.insert_text((40, 402), "Schema 2 - Trace vectoriel de test")
        page.set_rotation(rotation)
        return doc.tobytes(), image
