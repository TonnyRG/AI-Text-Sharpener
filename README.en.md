# AI Text Sharpener Studio

**Turn text in images into editable PowerPoint text boxes.** Import a screenshot, an AI-generated slide or an image-based PPTX. Studio runs OCR locally, matches installed fonts and redraws the text over the repaired background. No API key or image upload is required.

[简体中文](README.md) · [Quick start](#quick-start) · [Detailed guide in Chinese](docs/guide.md)

![The same Chinese and English text before OCR, after automatic redrawing and after three manual edits](docs/images/comparison.png)

The built-in test slide uses intentionally blurred text. The middle panel shows the automatic result. In the last panel we changed three lines, including “Precision in every letter” to “Edit text in PowerPoint”.

View the full slide at each step — [original](docs/images/original.png), [redrawn](docs/images/redrawn.png), [edited](docs/images/edited.png).

## Quick start

Studio 0.4.0 was tested on Fedora 44 with Python 3.12. On Linux, install Git, Python 3.12 with venv, fontconfig, a browser and fonts covering your input languages. The demo uses both Chinese and English. Initial setup requires internet access.

```bash
git clone https://github.com/TonnyRG/AI-Text-Sharpener.git
cd AI-Text-Sharpener
python3.12 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m ai_text_sharpener.studio
```

Open <http://127.0.0.1:8766>. The interface is in Chinese.

1. Select **加载测试示例** (load demo), then **识别本页** (recognize this page). For multiple slides, use **批量识别** (batch OCR).
2. Switch between **原图** (original) and **重绘** (redrawn). Select the English line, change its wording and adjust the font or position.
3. Choose **导出…** (export), then **PPTX → 可编辑文字** (editable text). Open the file in PowerPoint and edit the line again.

## Export options

| Format | What you get |
| --- | --- |
| Editable PPTX | Native text boxes for regular text over a bitmap background. Install matching fonts on the viewing computer. |
| Outlined PPTX | Fixed glyph shapes for consistent appearance across computers. Text cannot be typed over directly. |
| SVG | Vector glyph paths over a bitmap background. |
| PNG | A lossless image at the original resolution. |

## What to check

Horizontal Chinese and English text works best. Review spelling, spacing and alignment, especially for distorted glyphs or textured backgrounds. Use **保留原图** to keep the original pixels in a difficult region. Complex equations remain outlines. The optional LaTeX tools support manual typesetting.

Full-slide images are extracted directly. Complex slides require LibreOffice Impress and Poppler for static rendering. Studio does not reconstruct editable charts or animations.

[Report a problem](https://github.com/TonnyRG/AI-Text-Sharpener/issues/new) with steps to reproduce and a cropped, anonymized example. See the [contribution guide](CONTRIBUTING.md) and [Apache 2.0 license](LICENSE).
