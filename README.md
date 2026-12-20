# AI Text Sharpener · 图片文字转 PPT 文本框

[Windows 下载](https://github.com/TonnyRG/AI-Text-Sharpener/releases) · [Linux 安装](#linux) · [教程](docs/image-first.md) · [案例](docs/examples.md) · [English](README.en.md)

用 AI 画一页 PPT，标题、正文和插图可以一次生成。可把图片放进 PowerPoint 后，点击标题，选中的却是整张图。

AI Text Sharpener 把图里的文字换成**可编辑的 PowerPoint 文本框**。它会擦除背景上的原字，从本机选择相近的字体，尽量还原字号、字重和位置。

## 从一张图片到 10 个文本框

对比两张封面的左上角，课程名从「现代分析测试技术」改成了「文献精读」。标题、英文原文和出处也能分别修改，右侧的细胞插图保留在背景里。

| 原图 | 导出的 PPTX |
| --- | --- |
| [<img src="docs/images/dna-cover.png" width="480" alt="原始封面，左上角是现代分析测试技术">](docs/images/dna-cover.png) | [<img src="docs/images/workflow/redrawn.png" width="480" alt="导出后的封面，左上角已改为文献精读">](docs/images/workflow/redrawn.png) |
| [![原图标题中的形成受限，放大后笔画边缘模糊](docs/images/workflow/source-zoom.png)](docs/images/workflow/source-zoom.png) | [![导出后的同一处标题，笔画边缘清晰](docs/images/workflow/redrawn-zoom.png)](docs/images/workflow/redrawn-zoom.png) |

下排把标题里的「形成受限」放大了相同倍数。右图的笔画边缘更清晰，字形与原图略有差别。

[查看这页的生图提示词](docs/image-first.md) · [在 Colab 运行示例并下载 PPTX](https://colab.research.google.com/github/TonnyRG/AI-Text-Sharpener/blob/main/examples/image-to-pptx.ipynb)

## 快速开始

**Windows 10 / 11 x64**　从 [Releases](https://github.com/TonnyRG/AI-Text-Sharpener/releases) 下载 `AI-Text-Sharpener-Windows-x64.zip`，完整解压后双击 `Start Studio.cmd`。浏览器会自动打开编辑器。无需安装 Python。

**Linux**　按[安装步骤](#linux)启动后，打开 <http://127.0.0.1:8766>。

1. **导入**　拖入图片、PDF 或每页都是一张图片的 PPTX。也可以按 Ctrl+V 粘贴截图。
2. **校对**　点「识别本页」或「批量识别」。在「重绘」视图中点选文字框，就能改字、调字号或拖动位置。图表里不想改的部分可选「保留原图」。
3. **导出**　选「导出 → PPTX → 可编辑文字」。用 PowerPoint 打开新文件，点击文字即可继续编辑。

[![编辑器中选中了表格上方的标题，右侧可修改文字和字体](docs/images/studio.png)](docs/images/studio.png)

桌面版在本机处理文件，无需 API Key。上面的 Colab 示例在云端运行，使用的是公开样张。

## 哪些内容可以编辑？

| 中英文标题 | 图标下的说明 | 谱图旁的文字 |
| --- | --- | --- |
| [![C3aR1 汇报封面](docs/images/cases/cover.jpg)](docs/images/cases/cover.jpg) | [![五组图标和短标签](docs/images/cases/admet.jpg)](docs/images/cases/admet.jpg) | [![核磁共振谱图和中文说明](docs/images/cases/nmr.jpg)](docs/images/cases/nmr.jpg) |

- **标题、正文和数字**可以导出为文本框。识别结果需要校对，尤其是小字、单位和上下标。
- **插图、曲线和表格线**仍在背景图里。例如，表格里的数字可以单独改，但不能像操作 PowerPoint 表格那样插入一行。
- **公式**可以手动输入 LaTeX。复杂公式导出为矢量轮廓，不能在 PowerPoint 公式编辑器里修改。

如果要换电脑放映，缺少字体可能导致排版变化。可以另存一份「PPTX → 矢量轮廓」用于放映，保留可编辑版用于改稿。单页也可以导出为 SVG 或 PNG。

[查看图文混排、公式和谱图案例](docs/examples.md) · [使用手册](docs/guide.md) · [Windows 常见问题](docs/windows.md)

## Linux

需要 Git、Python 3.12（含 venv）、fontconfig、浏览器和所用语言的字体。首次安装需联网。

```bash
git clone https://github.com/TonnyRG/AI-Text-Sharpener.git
cd AI-Text-Sharpener
python3.12 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m ai_text_sharpener.studio
```

图片式 PPTX 可以直接导入。含有图表、形状等对象的幻灯片需要 LibreOffice Impress 和 Poppler，导入时会转成静态图片。

[反馈问题](https://github.com/TonnyRG/AI-Text-Sharpener/issues/new/choose) · [贡献指南](CONTRIBUTING.md) · [验证记录](docs/studio-validation.md) · [旧版命令行](docs/legacy-workflow.md) · [Apache 2.0](LICENSE)

[![Tests](https://github.com/TonnyRG/AI-Text-Sharpener/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/TonnyRG/AI-Text-Sharpener/actions/workflows/tests.yml)
