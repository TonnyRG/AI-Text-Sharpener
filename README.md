# AI Text Sharpener · 图片文字转 PPT 文本框

[Windows 下载](https://github.com/TonnyRG/AI-Text-Sharpener/releases) · [Linux 安装](#linux) · [教程](docs/image-first.md) · [案例](docs/examples.md) · [English](README.en.md)

相比于让 AI 直接生成 PPT 文件，使用生图模型逐页生成幻灯片，往往能获得更好的视觉效果，尤其是在插图设计、色彩搭配和图文布局方面。

然而，这种方式生成的幻灯片本质上是一张位图，其中的文字无法直接编辑，放大后也容易出现模糊、锯齿等问题。

AI Text Sharpener 旨在解决这一问题。通过文字识别、字体匹配和背景修复，将图片中的文字重新绘制为可编辑的 PowerPoint 文本框，同时尽可能保留原有的版式和视觉风格。

## 处理前后对比

下图是一张用生图模型制作的文献汇报封面。原图中，课程名、论文标题和右侧的细胞插图都在同一张 PNG 里。经 AI Text Sharpener 处理后，导出的幻灯片包含 **10 个可编辑的文本框**。

| 原图 | 导出的 PPTX |
| --- | --- |
| [<img src="docs/images/dna-cover.png" width="480" alt="原始封面，左上角是现代分析测试技术">](docs/images/dna-cover.png) | [<img src="docs/images/workflow/redrawn.png" width="480" alt="导出后的封面，左上角已改为文献精读">](docs/images/workflow/redrawn.png) |
| [![原图标题中的形成受限，放大后笔画边缘模糊](docs/images/workflow/source-zoom.png)](docs/images/workflow/source-zoom.png) | [![导出后的同一处标题，笔画边缘清晰](docs/images/workflow/redrawn-zoom.png)](docs/images/workflow/redrawn-zoom.png) |

**文字编辑**　示例中，左上角的课程名由「现代分析测试技术」改为「文献精读」。论文标题、英文原题和出处也可以分别修改，无需重新生成插图。

**放大效果**　下排是标题中「形成受限」四个字在相同放大倍数下的对比。重绘后，笔画边缘更清晰。由于程序从本机已安装的字体中选择最接近的一款，字形与原图可能略有差别。

[查看封面的制作过程和生图提示词](docs/image-first.md) · [用 Colab 生成示例 PPTX](https://colab.research.google.com/github/TonnyRG/AI-Text-Sharpener/blob/main/examples/image-to-pptx.ipynb)

## 哪些内容可以编辑？

导出时，每个需要重绘的文字区域都会单独处理。标题、正文和数字可以转成文本框，插图、图标和曲线则保留在背景中。

| 中英文标题 | 图标下的说明 | 谱图旁的文字 |
| --- | --- | --- |
| [![C3aR1 汇报封面](docs/images/cases/cover.jpg)](docs/images/cases/cover.jpg) | [![五组图标和短标签](docs/images/cases/admet.jpg)](docs/images/cases/admet.jpg) | [![核磁共振谱图和中文说明](docs/images/cases/nmr.jpg)](docs/images/cases/nmr.jpg) |

右侧的谱图页只需修改文字说明。如果程序也识别出了坐标轴上的数字，可以选中这些区域，点击「保留原图」，让坐标和曲线一起留在原图中。

[![编辑器中选中了表格上方的标题，右侧可修改文字和字体](docs/images/studio.png)](docs/images/studio.png)

上图中的表格也按文字区域处理。列名和单元格中的数值可以分别修改。由于表格线和底纹仍是图片，无法直接在 PowerPoint 中增删行列。

需要重新排版的公式可以手动输入 LaTeX。复杂公式会导出为矢量轮廓，放大后仍然清晰。如需修改公式，可以在编辑器中修改 LaTeX 源码后重新导出。

[查看更多实际案例](docs/examples.md)

## 快速开始

处理自己的文件时，建议使用桌面版。文字识别、字体匹配和背景修复均在本机完成，无需 API Key。上面的 Colab 示例使用公开样张，在云端运行。

- **Windows 10 / 11 x64**　从 [Releases](https://github.com/TonnyRG/AI-Text-Sharpener/releases) 下载 `AI-Text-Sharpener-Windows-x64.zip`，完整解压后双击 `Start Studio.cmd`。浏览器会自动打开编辑器。
- **Linux**　按[安装步骤](#linux)启动程序后，在浏览器中打开 <http://127.0.0.1:8766>。

### 从识别到导出

1. **导入文件。** 将图片、PDF 或图片式 PPTX 拖入编辑器。截图可以直接按 Ctrl+V 粘贴。
2. **识别文字。** 单页选择「识别本页」。整份演示文稿选择「批量识别」，已有校对结果时可选「仅处理未完成页面」。
3. **校对结果。** 在「原图」和「重绘」之间切换，检查文字内容和排版。选中文字框后，可在右侧修改内容和样式，或在画布上拖动文字框调整位置。
4. **导出文件。** 选择「导出 → PPTX → 可编辑文字」。用 PowerPoint 打开导出的文件，即可继续编辑。

### 选择导出格式

| 使用场景 | 导出格式 | 注意事项 |
| --- | --- | --- |
| 继续修改文稿 | PPTX · 可编辑文字 | 换电脑后如果缺少相应字体，排版可能发生变化 |
| 在其他电脑上放映 | PPTX · 矢量轮廓 | 字形固定，无法在 PowerPoint 中直接改字 |
| 在其他设计软件中使用 | SVG | 文字转为矢量路径，背景仍是位图 |
| 直接分享整页图片 | PNG | 按导入时的页面分辨率保存 |

[完整使用手册](docs/guide.md) · [Windows 安装与常见问题](docs/windows.md)

## Linux

需要 Git、Python 3.12（含 venv）、fontconfig、浏览器和所用语言的字体。首次安装需联网。

```bash
git clone https://github.com/TonnyRG/AI-Text-Sharpener.git
cd AI-Text-Sharpener
python3.12 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m ai_text_sharpener.studio
```

如果 PPTX 的每一页都是一张铺满页面的图片，程序会直接提取原图。含图表、形状等对象的页面需要先转成静态图片，Linux 用户还需安装 LibreOffice Impress 和 Poppler。

[反馈问题](https://github.com/TonnyRG/AI-Text-Sharpener/issues/new/choose) · [贡献指南](CONTRIBUTING.md) · [验证记录](docs/studio-validation.md) · [旧版命令行](docs/legacy-workflow.md) · [Apache 2.0](LICENSE)

[![Tests](https://github.com/TonnyRG/AI-Text-Sharpener/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/TonnyRG/AI-Text-Sharpener/actions/workflows/tests.yml)
