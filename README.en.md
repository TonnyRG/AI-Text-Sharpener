# AI Text Sharpener · Editable PowerPoint text from images

[Download for Windows](https://github.com/TonnyRG/AI-Text-Sharpener/releases) · [Linux setup](#linux) · [Slide tutorial](docs/image-first.en.md) · [Examples](docs/examples.md) · [简体中文](README.md)

Generating each slide as an image often gives an AI model more freedom to coordinate illustrations, colors and layout than asking it to produce a PowerPoint file directly.

The entire slide is then a single bitmap. The text is part of the image, so PowerPoint can’t edit it, and the edges of the letters can look blurry or jagged when enlarged.

AI Text Sharpener recognizes the text, finds similar fonts on your computer and repairs the background where the original lettering appeared. It places **editable PowerPoint text boxes** over that background, preserving the layout and visual style as closely as possible.

## Two ways to make the same slides

On the left, AI used PptxGenJS to build editable slides with PowerPoint text boxes and shapes. The images on the right come from presentations made with an image model. The slides on the left follow the wording, colors and general layout of the images on the right. They use no external artwork.

| AI-built PPTX | AI-generated image |
| --- | --- |
| [<img src="docs/images/workflow/receptor-direct.png" width="480" alt="Editable shapes and arrows in a receptor diagram">](docs/images/workflow/receptor-direct.png) | [<img src="docs/images/workflow/receptor-image.png" width="480" alt="Illustrated ligands, a receptor and proteins below the membrane">](docs/images/workflow/receptor-image.png) |
| [<img src="docs/images/workflow/route-direct.png" width="480" alt="Six numbered steps linked with arrows">](docs/images/workflow/route-direct.png) | [<img src="docs/images/workflow/route-image.png" width="480" alt="A separate illustration for each step of the workflow">](docs/images/workflow/route-image.png) |
| [<img src="docs/images/workflow/native.png" width="480" alt="A cell and folded DNA built from native shapes">](docs/images/workflow/native.png) | [<img src="docs/images/dna-cover.png" width="480" alt="A cell with a membrane, organelles and folded DNA">](docs/images/dna-cover.png) |

In the first pair, the two ligands appear as labeled ovals on the left and distinct molecular illustrations on the right. In the second, a funnel and a magnifying glass help distinguish two of the six numbered steps. In the third, zoom in on the cell to compare the organelles and folded DNA.

<details>
<summary>Two more comparisons · BRET diagrams and ADMET icons</summary>

| AI-built PPTX | AI-generated image |
| --- | --- |
| [<img src="docs/images/workflow/bret-direct.png" width="480" alt="Native shapes and labels in two BRET diagrams">](docs/images/workflow/bret-direct.png) | [<img src="docs/images/workflow/bret-image.png" width="480" alt="Illustrated BRET diagrams with glowing markers">](docs/images/workflow/bret-image.png) |
| [<img src="docs/images/workflow/admet-direct.png" width="480" alt="Five initials for ADMET properties">](docs/images/workflow/admet-direct.png) | [<img src="docs/images/workflow/admet-image.png" width="480" alt="ADMET initials paired with individual icons">](docs/images/workflow/admet-image.png) |

</details>

For rearranging arrows or changing a diagram in PowerPoint, the left-hand slides are easier to edit. To keep the artwork on the right and revise the wording, use AI Text Sharpener to redraw the text.

## Automatic export and manual editing

Import the [DNA cover from the third pair](docs/images/dna-cover.png) into AI Text Sharpener, choose **识别本页** and export a PPTX with **可编辑文字**. This slide produced **10 editable text boxes**. The left column shows the untouched export. The right column shows a separately reviewed version of the same source image.

| Automatic export | After manual editing |
| --- | --- |
| [<img src="docs/images/workflow/automatic.png" width="480" alt="Unedited export with different weights across the Chinese title">](docs/images/workflow/automatic.png) | [<img src="docs/images/workflow/reviewed.png" width="480" alt="Reviewed cover with consistent headings and a manually typeset ¹H NMR label">](docs/images/workflow/reviewed.png) |
| [<img src="docs/images/workflow/automatic-english.png" width="480" alt="The two lines use Montserrat and Calibri">](docs/images/workflow/automatic-english.png) | [<img src="docs/images/workflow/reviewed-english.png" width="480" alt="Both lines now use Open Sans">](docs/images/workflow/reviewed-english.png) |

The close-ups show the two lines of the English title. Automatic matching chose Montserrat for the first line and Calibri for the second. The presenter used Open Sans for both lines and adjusted the type size and spacing.

The presenter also matched the weight across all three lines of the Chinese title and shortened a phrase in the body text to “¹H NMR”.

### How does the text look when enlarged?

| Original image, enlarged | Automatic export, enlarged |
| --- | --- |
| [<img src="docs/images/workflow/source-zoom.png" width="480" alt="Soft edges in the original title">](docs/images/workflow/source-zoom.png) | [<img src="docs/images/workflow/automatic-zoom.png" width="480" alt="The same characters in the automatic export at the same magnification">](docs/images/workflow/automatic-zoom.png) |

Both close-ups show the same area of the title at the same magnification. The automatic export has sharper edges, though the letter shapes and positions still differ slightly from the original.

[Image prompt and walkthrough](docs/image-first.en.md) · [Manual editing examples](docs/examples.md) · [Try changing the course label in Colab](https://colab.research.google.com/github/TonnyRG/AI-Text-Sharpener/blob/main/examples/image-to-pptx.ipynb)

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
