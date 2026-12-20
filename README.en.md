# AI Text Sharpener · Editable PowerPoint text from images

[Download for Windows](https://github.com/TonnyRG/AI-Text-Sharpener/releases) · [Linux setup](#linux) · [Slide tutorial](docs/image-first.en.md) · [Examples](docs/examples.md) · [简体中文](README.md)

An image generator can lay out a whole slide, including the title, body text and artwork. The catch comes when you need to change a word. Click the title in PowerPoint and you select the entire picture.

AI Text Sharpener reads the text, removes the original lettering and puts **editable PowerPoint text boxes** in its place. It looks for similar fonts on your computer and keeps the illustration in the background.

## One image, 10 editable text boxes

On this journal club cover, the green course label changed from “现代分析测试技术” to “文献精读”. You can edit the title and citation separately. The cell illustration stays in the background.

| Original image | Exported PowerPoint slide |
| --- | --- |
| [<img src="docs/images/dna-cover.png" width="480" alt="Original cover with a long green course name">](docs/images/dna-cover.png) | [<img src="docs/images/workflow/redrawn.png" width="480" alt="Exported cover with the shorter course name and the same cell illustration">](docs/images/workflow/redrawn.png) |
| [![Soft edges in the original title](docs/images/workflow/source-zoom.png)](docs/images/workflow/source-zoom.png) | [![Sharp edges in the exported title](docs/images/workflow/redrawn-zoom.png)](docs/images/workflow/redrawn-zoom.png) |

The bottom row shows the same four characters at the same magnification. The editable text stays sharp as you zoom in. Letter shapes may differ slightly depending on your installed fonts.

[See the image prompt](docs/image-first.en.md) · [Run the example in Colab and download a PPTX](https://colab.research.google.com/github/TonnyRG/AI-Text-Sharpener/blob/main/examples/image-to-pptx.ipynb)

## Quick start

**Windows 10 / 11 x64** — Download `AI-Text-Sharpener-Windows-x64.zip` from [Releases](https://github.com/TonnyRG/AI-Text-Sharpener/releases). Extract the entire ZIP and double-click `Start Studio.cmd`. The editor opens in your browser. Python is included.

**Linux** — Follow the [setup instructions](#linux), then open <http://127.0.0.1:8766>.

The interface is in Chinese.

1. **Import a slide.** Drag in an image, a PDF or a PPTX with one full-slide image per page. You can also paste a screenshot with Ctrl+V.
2. **Review the text.** Choose **识别本页** for one slide or **批量识别** for the deck. In **重绘**, click a text box to edit, resize or move it. Select **保留原图** to leave a region untouched.
3. **Export.** Choose **导出 → PPTX → 可编辑文字**. Open the new file in PowerPoint and click a text box to keep editing.

[![Editing the heading above a data table in Studio](docs/images/studio.png)](docs/images/studio.png)

The desktop app processes files locally without an API key. The Colab demo runs in the cloud on a public sample.

## What can you edit?

| Bilingual titles | Captions under icons | Text beside plots |
| --- | --- | --- |
| [![C3aR1 cover](docs/images/cases/cover.jpg)](docs/images/cases/cover.jpg) | [![Five icons and their labels](docs/images/cases/admet.jpg)](docs/images/cases/admet.jpg) | [![NMR spectra beside editable commentary](docs/images/cases/nmr.jpg)](docs/images/cases/nmr.jpg) |

- **Titles, paragraphs and numbers** can become text boxes. Check small print, units and subscripts against the source.
- **Artwork, plotted curves and table borders** stay in the background image. You can change a value in a table, but you can’t insert a new row as you would in a PowerPoint table.
- **Equations** can be entered manually in LaTeX. Complex equations export as vector outlines and cannot be edited in PowerPoint’s equation editor.

PowerPoint may substitute fonts on another computer. For a fixed appearance, export a second copy with **PPTX → 矢量轮廓** (outlines). Keep the editable copy for revisions. You can also export a slide as SVG or PNG.

[Slide examples](docs/examples.md) · [User manual in Chinese](docs/guide.md) · [Windows guide](docs/windows.md)

## Linux

Install Git, Python 3.12 with venv, fontconfig, a browser and fonts for the languages on your slides. Initial setup requires internet access.

```bash
git clone https://github.com/TonnyRG/AI-Text-Sharpener.git
cd AI-Text-Sharpener
python3.12 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m ai_text_sharpener.studio
```

Studio extracts full-slide images directly. Slides with charts, shapes or other objects require LibreOffice Impress and Poppler on Linux. They import as static images.

[Report a problem](https://github.com/TonnyRG/AI-Text-Sharpener/issues/new/choose) · [Contributing](CONTRIBUTING.md) · [Apache 2.0](LICENSE)

[![Tests](https://github.com/TonnyRG/AI-Text-Sharpener/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/TonnyRG/AI-Text-Sharpener/actions/workflows/tests.yml)
