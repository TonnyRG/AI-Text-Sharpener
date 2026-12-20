"""Replay plain, manually adjusted lines from a local Studio calibration ZIP."""
import argparse
import json
import statistics
import zipfile

import numpy as np
from PIL import Image

from ai_text_sharpener.fidelity import fit_region


def evaluate(path):
    """Compare on paired crops only. User edits are references, not ground truth."""
    results = {'recorded': [], 'replayed': []}
    skipped = failed = 0
    with zipfile.ZipFile(path) as z:
        if z.getinfo('samples.json').file_size > 64_000_000:
            raise ValueError('样本索引过大，请分批导出。')
        report = json.loads(z.read('samples.json'))
        if report.get('schema') != 1:
            raise ValueError('不支持的样本格式。')
        for entry in report['samples']:
            initial, reference = entry['before'], entry['after']
            text = initial['text']
            # A rewrite, angle change or deliberate move to another part of
            # the slide cannot be scored as an automatic fitting correction.
            if (text != reference['text'] or not text.strip() or len(text) > 512 or not initial.get('font')
                    or not reference.get('font') or initial.get('rotation') or reference.get('rotation')
                    or not initial.get('enabled') or not reference.get('enabled')
                    or not set(entry['changed']) <= {'font', 'font_size', 'letter_spacing', 'x', 'y'}
                    or max(abs(initial[k]-reference[k]) for k in ('x', 'y')) > initial['font_size']*.3):
                skipped += 1
                continue
            with z.open(entry['image']) as stream, Image.open(stream, formats=['PNG']) as im:
                if im.width * im.height > 1_500_000:
                    skipped += 1
                    continue
                crop = np.asarray(im.convert('RGB'))
            try:
                fit = fit_region(crop, dict(text=text, bbox=[0, 0, crop.shape[1], crop.shape[0]], enabled=True))
            except ValueError:
                failed += 1
                continue
            if not fit['enabled']:
                failed += 1
                continue
            fit.update(font=fit['font_label'], x=fit['x']+entry['origin'][0], y=fit['y']+entry['origin'][1])
            for key, item in [('recorded', initial), ('replayed', fit)]:
                results[key].append(dict(face_match=int(item['font'] == reference['font']),
                    size_error_px=abs(item['font_size']-reference['font_size']),
                    spacing_error_px=abs(item.get('letter_spacing', 0)-reference.get('letter_spacing', 0)),
                    position_error_px=((item['x']-reference['x'])**2+(item['y']-reference['y'])**2)**.5))
    summary = dict(paired=len(results['recorded']), skipped=skipped, failed=failed)
    for key, rows in results.items():
        if rows:
            summary[key] = {k: round(statistics.mean(r[k] for r in rows), 4) for k in rows[0]}
    return summary


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('samples', help='本机导出的校正样本 ZIP')
    print(json.dumps(evaluate(parser.parse_args().samples), indent=2))
