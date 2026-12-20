"""Controlled synthetic benchmark for the fitter, independent of OCR and PPTX."""
import json
import time

import cv2
import numpy as np

from ai_text_sharpener.fidelity import fit_region
from ai_text_sharpener.typography import font_catalog, render_mask


CASES = {
    'Liberation Sans': ['Ag', 'Title 100% 6,738'],
    'Source Han Sans CN': ['研究生新生见面会', '核磁共振研究揭示 DNA i-motif 结构的形成受限'],
}


def measure(fonts, text):
    for font in fonts:
        for size, spacing in [(27, 1), (53, 0), (90, 3), (144, 2)]:
            mask, _ = render_mask(font, text, size, spacing)
            for blur in (.55, 1.4):
                soft = cv2.GaussianBlur(np.pad(mask, 12), (0, 0), blur)
                image = np.repeat((255 - 230 * soft)[:, :, None], 3, axis=2).astype('uint8')
                box = [4, 4, image.shape[1] - 8, image.shape[0] - 8]
                fit = fit_region(image, dict(text=text, bbox=box, enabled=True), fonts)
                yield [int(fit['enabled'] and fit['font_id'] == font),
                       abs(fit['font_size'] - size), abs(fit['letter_spacing'] - spacing),
                       abs(fit['x'] - 12) + abs(fit['y'] - 12)]


def main():
    rows = []
    faces = {}
    start = time.monotonic()
    for family, labels in CASES.items():
        selected = [f for f in font_catalog().values()
                    if f['family'] == family and f['style'] in ('Regular', 'Medium', 'Bold')]
        if len(selected) < 2:
            raise SystemExit(f'Install at least two weights of {family} to run this benchmark.')
        faces[family] = [f['style'] for f in selected]
        for text in labels:
            rows.extend(measure([f['id'] for f in selected], text))
    data = np.array(rows)
    print(json.dumps(dict(faces=faces, cases=len(rows), correct_faces=int(data[:, 0].sum()),
                          mean_size_error_px=data[:, 1].mean(), mean_spacing_error_px=data[:, 2].mean(),
                          mean_position_l1_px=data[:, 3].mean(),
                          seconds=round(time.monotonic() - start, 2)), indent=2))


if __name__ == '__main__':
    main()
