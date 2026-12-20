# AI Text Sharpener · Editable PowerPoint text from images

[Download for Windows](https://github.com/TonnyRG/AI-Text-Sharpener/releases) · [Linux setup](#linux) · [Slide tutorial](docs/image-first.en.md) · [Examples](docs/examples.md) · [简体中文](README.md)

Generating each slide as an image often gives an AI model more freedom to coordinate illustrations, colors and layout than asking it to produce a PowerPoint file directly.

The entire slide is then a single bitmap. The text is part of the image, so PowerPoint can’t edit it, and the edges of the letters can look blurry or jagged when enlarged.

AI Text Sharpener recognizes the text, finds similar fonts on your computer and repairs the background where the original lettering appeared. It places **editable PowerPoint text boxes** over that background, preserving the layout and visual style as closely as possible.

## Before and after

This journal club cover started as a single PNG. The course name, paper title and cell illustration were all part of the same image. The exported slide contains **10 editable text boxes**.

| Original image | Exported PowerPoint slide |
| --- | --- |
| [<img src="docs/images/dna-cover.png" width="480" alt="Original cover with a long green course name">](docs/images/dna-cover.png) | [<img src="docs/images/workflow/redrawn.png" width="480" alt="Exported cover with the shorter course name and the same cell illustration">](docs/images/workflow/redrawn.png) |
| [![Soft edges in the original title](docs/images/workflow/source-zoom.png)](docs/images/workflow/source-zoom.png) | [![Sharp edges in the exported title](docs/images/workflow/redrawn-zoom.png)](docs/images/workflow/redrawn-zoom.png) |

**Editing the text.** In the exported slide, the course name at the top left changed from “现代分析测试技术” to “文献精读”. The title and citation can also be edited independently without regenerating the illustration.

**Enlarging the title.** The bottom row shows the same four characters at the same magnification. The redrawn text has sharper edges. Letter shapes may differ slightly because the app uses the closest available font on your computer.

[See the prompt and walkthrough](docs/image-first.en.md) · [Generate the sample PPTX in Colab](https://colab.research.google.com/github/TonnyRG/AI-Text-Sharpener/blob/main/examples/image-to-pptx.ipynb)

## What can you edit?

Studio processes each text region separately. Headings, body text and numbers can become PowerPoint text boxes. Illustrations, icons and plotted curves stay in the background.

| Bilingual titles | Captions under icons | Text beside plots |
| --- | --- | --- |
| [![C3aR1 cover](docs/images/cases/cover.jpg)](docs/images/cases/cover.jpg) | [![Five icons and their labels](docs/images/cases/admet.jpg)](docs/images/cases/admet.jpg) | [![NMR spectra beside editable commentary](docs/images/cases/nmr.jpg)](docs/images/cases/nmr.jpg) |

On the slide with the spectra, only the commentary needs editing. If Studio detects numbers on the axes, select those regions and choose **保留原图** to keep the labels together with the curves.

[![Editing the heading above a data table in Studio](docs/images/studio.png)](docs/images/studio.png)

In the table above, you can edit column headings and individual values. The grid lines and shading remain part of the image, so PowerPoint can’t insert or delete rows and columns.

Enter equations manually in LaTeX. Complex equations export as vector outlines that stay sharp when enlarged. To revise an equation, edit the LaTeX in Studio and export again.

[Browse the slide examples](docs/examples.md)

## Quick start

Use the desktop app for your own files. Text recognition, font matching and background repair run locally without an API key. The Colab demo runs in the cloud using a public sample.

- **Windows 10 / 11 x64** — Download `AI-Text-Sharpener-Windows-x64.zip` from [Releases](https://github.com/TonnyRG/AI-Text-Sharpener/releases). Extract the entire ZIP and double-click `Start Studio.cmd`. The editor opens in your browser.
- **Linux** — Follow the [setup instructions](#linux), then open <http://127.0.0.1:8766>.

### From recognition to export

The interface is in Chinese. The steps below include the labels you’ll see in the editor.

1. **Import a file.** Drag in an image, a PDF or a PPTX with a full-page image on each slide. You can also paste a screenshot with Ctrl+V.
2. **Recognize the text.** Choose **识别本页** for one page or **批量识别** for the deck. Choose **仅处理未完成页面** to skip pages you’ve already reviewed.
3. **Review the results.** Switch between **原图** (original) and **重绘** (redrawn). Select a text box to edit its content or style in the right panel. Drag the box to adjust its position.
4. **Export the slides.** Choose **导出 → PPTX → 可编辑文字**. Open the file in PowerPoint to continue editing.

### Choose an export format

| Goal | Format | What to expect |
| --- | --- | --- |
| Keep editing | PPTX · 可编辑文字 | Missing fonts on another computer can change the layout. |
| Present on another computer | PPTX · 矢量轮廓 | Outlines preserve the lettering but prevent direct text edits. |
| Use a slide in a design app | SVG | Text becomes vector paths over a bitmap background. |
| Share a slide as an image | PNG | The image keeps the imported page resolution. |

[User manual in Chinese](docs/guide.md) · [Windows setup and troubleshooting](docs/windows.md)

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
