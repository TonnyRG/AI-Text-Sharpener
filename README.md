# AI Text Sharpener · 图片文字转 PPT 文本框

[Windows 下载](https://github.com/TonnyRG/AI-Text-Sharpener/releases) · [Linux 安装](#linux) · [教程](docs/image-first.md) · [案例](docs/examples.md) · [English](README.en.md)

相比于让 AI 直接生成 PPT 文件，使用生图模型逐页生成幻灯片，往往能获得更好的视觉效果，尤其是在插图设计、色彩搭配和图文布局方面。

然而，这种方式生成的幻灯片本质上是一张位图，其中的文字无法直接编辑，放大后也容易出现模糊、锯齿等问题。

AI Text Sharpener 旨在解决这一问题。通过文字识别、字体匹配和背景修复，将图片中的文字重新绘制为可编辑的 PowerPoint 文本框，同时尽可能保留原有的版式和视觉风格。

## 同一页内容，两种制作方式

右栏选自用生图模型制作的汇报。左栏由 AI 参照右栏的内容和布局，用 PptxGenJS 直接生成 PPT。左栏的插图只用了 PowerPoint 自带的形状，文字和图形都能单独编辑。

| AI 直接制作 PPT | AI 整页生图 |
| --- | --- |
| [<img src="docs/images/workflow/receptor-direct.png" width="480" alt="受体示意图用椭圆、矩形和箭头表示分子间的关系">](docs/images/workflow/receptor-direct.png) | [<img src="docs/images/workflow/receptor-image.png" width="480" alt="整页生图展示配体、跨膜受体和膜下蛋白的不同形态">](docs/images/workflow/receptor-image.png) |
| [<img src="docs/images/workflow/route-direct.png" width="480" alt="技术路线用编号和箭头串起六个步骤">](docs/images/workflow/route-direct.png) | [<img src="docs/images/workflow/route-image.png" width="480" alt="技术路线中每一步都有对应的图标">](docs/images/workflow/route-image.png) |
| [<img src="docs/images/workflow/native.png" width="480" alt="用圆形和线条绘制细胞与折叠的 DNA">](docs/images/workflow/native.png) | [<img src="docs/images/dna-cover.png" width="480" alt="细胞插图中可以看到细胞膜、细胞器和折叠的 DNA">](docs/images/dna-cover.png) |

技术路线图里的六个步骤，两边都能排得整齐。区别在于，左图要读到下方的文字才知道第 3 步和第 5 步分别做什么，右图的漏斗和放大镜则直接提示了「特征选择」和「验证集择优」。两张封面上，差异更明显的是蛋白质的形态和细胞内部的细节。

<details>
<summary>再看两组对照 · BRET 双栏图解和 ADMET 五组图标</summary>

| AI 直接制作 PPT | AI 整页生图 |
| --- | --- |
| [<img src="docs/images/workflow/bret-direct.png" width="480" alt="用几何形状表示两种 BRET 检测中的标签位置">](docs/images/workflow/bret-direct.png) | [<img src="docs/images/workflow/bret-image.png" width="480" alt="用分子插图和发光标记展示两种 BRET 检测">](docs/images/workflow/bret-image.png) |
| [<img src="docs/images/workflow/admet-direct.png" width="480" alt="用五个首字母表示 ADMET 的五项性质">](docs/images/workflow/admet-direct.png) | [<img src="docs/images/workflow/admet-image.png" width="480" alt="五个首字母分别配有对应图标">](docs/images/workflow/admet-image.png) |

</details>

如果需要在 PowerPoint 里移动箭头或改画流程，左栏更方便。如果想保留右栏的插图，只改标题和正文，可以先用 AI Text Sharpener 重绘文字。

## 从自动重绘到人工润色

将第三组右侧的 [DNA 封面](docs/images/dna-cover.png)导入 AI Text Sharpener，选择「识别本页」，再以「可编辑文字」导出 PPTX。这一页生成了 **10 个可编辑的文本框**。下图展示了未经调整的导出结果，以及同一张原图经过人工校对和排版后的版本。

| 自动重绘后 | 人工润色后 |
| --- | --- |
| [<img src="docs/images/workflow/automatic.png" width="480" alt="未经人工调整的 PPTX，三行中文标题的字重不完全一致">](docs/images/workflow/automatic.png) | [<img src="docs/images/workflow/reviewed.png" width="480" alt="人工润色后导出的同一页，标题和英文排版已统一，正文改用 ¹H NMR">](docs/images/workflow/reviewed.png) |
| [<img src="docs/images/workflow/automatic-english.png" width="480" alt="自动重绘的两行英文分别使用 Montserrat 和 Calibri">](docs/images/workflow/automatic-english.png) | [<img src="docs/images/workflow/reviewed-english.png" width="480" alt="人工统一为 Open Sans 后的两行英文">](docs/images/workflow/reviewed-english.png) |

下排放大了两行英文标题。自动匹配时，第一行使用 Montserrat，第二行使用 Calibri，字形和粗细不一致。人工润色后，两行统一使用 Open Sans，并调整了字号和字距。

人工版还统一了三行中文标题的字重，将正文中的「研究者用一维氢谱」改为「¹H NMR」。

### 放大后，文字有多清晰？

| 原图放大 | 自动重绘后放大 |
| --- | --- |
| [<img src="docs/images/workflow/source-zoom.png" width="480" alt="原图标题中「形成受限」的笔画边缘">](docs/images/workflow/source-zoom.png) | [<img src="docs/images/workflow/automatic-zoom.png" width="480" alt="自动导出后相同位置的四个字，笔画清晰且字形略有变化">](docs/images/workflow/automatic-zoom.png) |

两图取自标题的同一位置，放大倍数相同。自动重绘后，笔画边缘更清晰，但字体和位置仍与原图略有差别。

[查看生图提示词和操作步骤](docs/image-first.md) · [查看人工校对过程](docs/examples.md) · [在 Colab 试改课程名](https://colab.research.google.com/github/TonnyRG/AI-Text-Sharpener/blob/main/examples/image-to-pptx.ipynb)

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
