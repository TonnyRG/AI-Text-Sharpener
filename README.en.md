# AI Text Sharpener · Images to editable PowerPoint slides

[简体中文](README.md) · [Prompts and walkthrough](docs/image-first.en.md) · [Windows portable](https://github.com/TonnyRG/AI-Text-Sharpener/releases) · [Linux setup](#linux) · [Try in Colab](https://colab.research.google.com/github/TonnyRG/AI-Text-Sharpener/blob/main/examples/image-to-pptx.ipynb) · [Gallery](docs/examples.md)

When I’m making slides for journal club, I often prefer the illustrations I get by asking an image model to draw the whole slide. The cover on the right is one example.

The lettering gets blurry when I zoom in. And if I want to change the course name, all I can select in PowerPoint is the entire picture.

That’s why I built AI Text Sharpener. It removes the lettering from the image and puts editable PowerPoint text boxes in its place.

| PowerPoint shapes and text | Full-slide AI image |
| --- | --- |
| [<img src="docs/images/workflow/native.png" width="480" alt="Native PowerPoint shapes form a cell and folded DNA">](docs/images/workflow/native.png) | [<img src="docs/images/dna-cover.png" width="480" alt="An illustrated cell extends beyond the slide edge, with folded DNA and organelles">](docs/images/dna-cover.png) |

The left slide is a PptxGenJS recreation of the journal club cover on the right. Both use the same wording.

## Text detail

The close-ups below show the title on the right before and after redrawing.

| Original image, enlarged | Editable PPTX, same magnification |
| --- | --- |
| [![Original title detail](docs/images/workflow/source-zoom.png)](docs/images/workflow/source-zoom.png) | [![The same four characters rendered as native text](docs/images/workflow/redrawn-zoom.png)](docs/images/workflow/redrawn-zoom.png) |

In the exported slide, the course name at the top left now reads “文献精读”. All 10 text boxes are editable in PowerPoint. The cell illustration stays in the background.

[![Rendered PPTX with the new course name at the top left](docs/images/workflow/redrawn.png)](docs/images/workflow/redrawn.png)

[Original PNG](docs/images/dna-cover.png) · [Image prompt and walkthrough](docs/image-first.en.md) · [Generate the sample PPTX in Colab](https://colab.research.google.com/github/TonnyRG/AI-Text-Sharpener/blob/main/examples/image-to-pptx.ipynb)

## Other slides from my talks

| [Scientific illustrations](docs/examples.md#插图与双色标注--illustrated-slides) | [Icons and columns](docs/examples.md#图标与分栏--icons-and-columns) | [Spectra and text](docs/examples.md#谱图与正文--spectra-beside-editable-text) |
| --- | --- | --- |
| [![C3aR1 and its ligands](docs/images/cases/cover.jpg)](docs/images/cases/cover.jpg) | [![Five ADMET icons](docs/images/cases/admet.jpg)](docs/images/cases/admet.jpg) | [![NMR traces beside editable commentary](docs/images/cases/nmr.jpg)](docs/images/cases/nmr.jpg) |

On the right, I kept the published spectra intact and redrew the surrounding text. [More examples and sources](docs/examples.md)

## Quick start

The desktop app accepts PNG, JPG and image-based PPTX files. Chinese and English OCR, font matching and background repair run locally without an API key. The Colab example runs in the cloud. Choose **Run all** to download the sample PPTX. Use the desktop app for private files.

### Windows 10 / 11 x64

Download `AI-Text-Sharpener-Windows-x64.zip` from [Releases](https://github.com/TonnyRG/AI-Text-Sharpener/releases). Extract everything and double-click `Start Studio.cmd`. Python is included. See the [Windows guide](docs/windows.md).

### Linux

Studio 0.4.0 was tested on Fedora 44 with Python 3.12. On Linux, install Git, Python 3.12 with venv, fontconfig, a browser and fonts covering your input languages. The demo uses both Chinese and English. Initial setup requires internet access.

```bash
git clone https://github.com/TonnyRG/AI-Text-Sharpener.git
cd AI-Text-Sharpener
python3.12 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m ai_text_sharpener.studio
```

### Recognize and export text

Open <http://127.0.0.1:8766>. The interface is in Chinese.

1. Drag in an image or PPTX and select **识别本页** (current page) or **批量识别** (batch OCR).
2. Compare **原图** (original) with **重绘** (redrawn). Select a text box to edit the wording, font or position.
3. Choose **导出 → PPTX → 可编辑文字** (export as editable text) and open the file in PowerPoint.

[![Editing a title above a table in Studio](docs/images/studio.png)](docs/examples.md)

## Export options

| Format | What you get |
| --- | --- |
| Editable PPTX | Native text boxes for regular text over a bitmap background. Install matching fonts on the viewing computer. |
| Outlined PPTX | Fixed glyph shapes for consistent appearance across computers. Text cannot be typed over directly. |
| SVG | Vector glyph paths over a bitmap background. |
| PNG | A lossless image at the original resolution. |

## Limitations

Horizontal Chinese and English text works best. Review spelling, spacing and alignment, especially for distorted glyphs or textured backgrounds. Use **保留原图** to keep the original pixels in a difficult region. Complex equations remain outlines. The optional LaTeX tools support manual typesetting.

Full-slide images are extracted directly. Complex slides require LibreOffice Impress and Poppler for static rendering. Studio does not reconstruct editable charts or animations.

[Report a problem](https://github.com/TonnyRG/AI-Text-Sharpener/issues/new/choose) with steps to reproduce and a cropped, anonymized example. See the [contribution guide](CONTRIBUTING.md) and [Apache 2.0 license](LICENSE).

[![Tests](https://github.com/TonnyRG/AI-Text-Sharpener/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/TonnyRG/AI-Text-Sharpener/actions/workflows/tests.yml)
