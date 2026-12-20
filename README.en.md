# AI Text Sharpener · Image to editable PowerPoint

[简体中文](README.md) · [Windows portable](https://github.com/TonnyRG/AI-Text-Sharpener/releases) · [Windows guide](docs/windows.md) · [Linux setup](#linux) · [Real slide examples](docs/examples.md) · [Report an issue](https://github.com/TonnyRG/AI-Text-Sharpener/issues/new/choose)

Turn a screenshot, an AI-generated slide or an image-based PPTX into **native PowerPoint text boxes** over the original artwork. Studio runs Chinese and English OCR, matches installed fonts and repairs the background behind each line. The desktop app works locally without an API key.

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/TonnyRG/AI-Text-Sharpener/blob/main/examples/image-to-pptx.ipynb)
[![Tests](https://github.com/TonnyRG/AI-Text-Sharpener/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/TonnyRG/AI-Text-Sharpener/actions/workflows/tests.yml)

[![A real journal club slide in Studio with ten editable text regions and an intact illustration](docs/images/dna-reviewed.png)](docs/examples.md)

This journal club slide started as [one PNG](docs/images/dna-cover.png). The green outlines are editor controls. Here the presenter replaced a Chinese phrase with “¹H NMR” while keeping the illustration in place.

| Original image | After redrawing and a manual edit |
| --- | --- |
| ![Original Chinese text](docs/images/before.png) | ![Edited line with superscript in ¹H NMR](docs/images/after.png) |

**Try it without installing Studio.** Open the [Google Colab demo](https://colab.research.google.com/github/TonnyRG/AI-Text-Sharpener/blob/main/examples/image-to-pptx.ipynb) and choose **Run all**. It runs OCR on the public slide in the cloud, changes the top-left course label to “文献精读” and downloads a PPTX. Click the label in PowerPoint to edit it again. Use the local app for private slides.

## More real slides

| [Illustrations](docs/examples.md) | [Icons and columns](docs/examples.md) | [Spectra and text](docs/examples.md) |
| --- | --- | --- |
| [![C3aR1](docs/images/cases/cover.jpg)](docs/images/cases/cover.jpg) | [![ADMET](docs/images/cases/admet.jpg)](docs/images/cases/admet.jpg) | [![DNA NMR](docs/images/cases/nmr.jpg)](docs/images/cases/nmr.jpg) |

[Browse the gallery and see the editing steps](docs/examples.md)

## Quick start

**Windows 10 / 11 x64** · Download `AI-Text-Sharpener-Windows-x64.zip` from [Releases](https://github.com/TonnyRG/AI-Text-Sharpener/releases). Extract everything and double-click `Start Studio.cmd`. Python is included. See the [Windows guide](docs/windows.md).

### Linux

Studio 0.4.0 was tested on Fedora 44 with Python 3.12. On Linux, install Git, Python 3.12 with venv, fontconfig, a browser and fonts covering your input languages. The demo uses both Chinese and English. Initial setup requires internet access.

```bash
git clone https://github.com/TonnyRG/AI-Text-Sharpener.git
cd AI-Text-Sharpener
python3.12 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m ai_text_sharpener.studio
```

Open <http://127.0.0.1:8766>. The interface is in Chinese.

1. Drag in the [original PNG](docs/images/dna-cover.png), then select **识别本页** (recognize this page). For multiple slides, use **批量识别** (batch OCR).
2. Switch between **原图** (original) and **重绘** (redrawn). Select the course label in the top left, change its wording and adjust the font or position.
3. Choose **导出…** (export), then **PPTX → 可编辑文字** (editable text). Open the file in PowerPoint and edit the line again.

[![Editing a title above a table in Studio](docs/images/studio.png)](docs/examples.md)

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

[Report a problem](https://github.com/TonnyRG/AI-Text-Sharpener/issues/new/choose) with steps to reproduce and a cropped, anonymized example. See the [contribution guide](CONTRIBUTING.md) and [Apache 2.0 license](LICENSE).

If Studio saved you some retyping, consider starring the [repository](https://github.com/TonnyRG/AI-Text-Sharpener).
