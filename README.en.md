# AI Text Sharpener · Draw slides with AI, edit the text in PowerPoint

[简体中文](README.md) · [Prompts and walkthrough](docs/image-first.en.md) · [Windows portable](https://github.com/TonnyRG/AI-Text-Sharpener/releases) · [Linux setup](#linux) · [Try in Colab](https://colab.research.google.com/github/TonnyRG/AI-Text-Sharpener/blob/main/examples/image-to-pptx.ipynb) · [Gallery](docs/examples.md)

For an illustrated slide, try asking an image model to **draw the entire page**, including the layout and lettering. If you like the artwork but need to change the wording, AI Text Sharpener turns the text in that image into editable PowerPoint text boxes.

## One brief, two ways to build a slide

| Generate a PPTX directly | Generate a full-slide image |
| --- | --- |
| [<img src="docs/images/workflow/native.png" width="480" alt="Native PowerPoint shapes form a cell and folded DNA">](docs/images/workflow/native.png) | [<img src="docs/images/dna-cover.png" width="480" alt="An illustrated cell extends beyond the slide edge, with folded DNA and organelles">](docs/images/dna-cover.png) |
| Edit the shapes and text independently. | The art fills the page, but PowerPoint selects it all as one picture. |

Both covers use the same copy, navy and green palette, and left-hand text column. We built the left example with PptxGenJS for this comparison. The PNG on the right comes from a real journal club talk. Open it to see how the membrane, organelles and folded DNA fit together.

## Where this works well

| [Scientific illustrations](docs/examples.md#插图与双色标注--illustrated-slides) | [Icons and columns](docs/examples.md#图标与分栏--icons-and-columns) | [Spectra and text](docs/examples.md#谱图与正文--spectra-beside-editable-text) |
| --- | --- | --- |
| [![C3aR1 and its ligands](docs/images/cases/cover.jpg)](docs/images/cases/cover.jpg) | [![Five ADMET icons](docs/images/cases/admet.jpg)](docs/images/cases/admet.jpg) | [![NMR traces beside editable commentary](docs/images/cases/nmr.jpg)](docs/images/cases/nmr.jpg) |

These [reviewed slides](docs/examples.md) come from real talks. On the right, the presenter kept the published spectra intact and edited the commentary beside them.

## What if the course name changes tomorrow?

Zoom in on a PNG and the letters soften. Even a one-word correction means covering the old letters and repairing the background.

Drop the slide into **Studio**. It recognizes Chinese and English text locally, matches installed fonts, repairs the background and places the text back on the slide. We changed the course name at the top left to “文献精读” (journal club). The exported PPTX contains **10 native text boxes** over the original illustration.

| Original image, enlarged | Editable PPTX, same magnification |
| --- | --- |
| [![Original title detail](docs/images/workflow/source-zoom.png)](docs/images/workflow/source-zoom.png) | [![The same four characters rendered as native text](docs/images/workflow/redrawn-zoom.png)](docs/images/workflow/redrawn-zoom.png) |

[![Rendered PPTX with the new course name at the top left](docs/images/workflow/redrawn.png)](docs/images/workflow/redrawn.png)

**Try the edit yourself.** Open the [Google Colab demo](https://colab.research.google.com/github/TonnyRG/AI-Text-Sharpener/blob/main/examples/image-to-pptx.ipynb) and choose **Run all**. In the downloaded PPTX, click “文献精读” and type a new label. Colab processes the [public PNG](docs/images/dna-cover.png) in the cloud. For private slides, use the local app. No API key required.

[Make your own deck with a sample prompt, review checklist and comparison notes →](docs/image-first.en.md)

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

[![Tests](https://github.com/TonnyRG/AI-Text-Sharpener/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/TonnyRG/AI-Text-Sharpener/actions/workflows/tests.yml)
