# AI Text Sharpener · 图片转可编辑 PPT

[English](README.en.md) · [生图提示词与教程](docs/image-first.md) · [Windows 便携版](https://github.com/TonnyRG/AI-Text-Sharpener/releases) · [Linux 安装](#linux) · [在线试用](https://colab.research.google.com/github/TonnyRG/AI-Text-Sharpener/blob/main/examples/image-to-pptx.ipynb) · [使用手册](docs/guide.md)

用生图模型制作 PPT，可以把插图、标题和正文一起排在一张图里。导入 PowerPoint 后，整页只能作为一张图片选中，文字放大后也容易发糊。

AI Text Sharpener 识别图中的文字，匹配字体、字号和位置，再将文字导出为可编辑的 PowerPoint 文本框。插图保留在背景里。

| 用 PptxGenJS 排版 | 用生图模型画整页 |
| --- | --- |
| [<img src="docs/images/workflow/native.png" width="480" alt="原生 PPTX 封面，右边的细胞由几何形状组成">](docs/images/workflow/native.png) | [<img src="docs/images/dna-cover.png" width="480" alt="整页生图封面，细胞膜延伸到页边，折叠的 DNA 与细胞器融入同一幅插图">](docs/images/dna-cover.png) |

两张封面的文字相同。左图用 PowerPoint 的文本框和几何形状复刻，右图是文献汇报使用的整页 PNG。

## 重绘效果

下图截取了右侧封面标题里的「形成受限」四个字，放大倍数相同。

| 原图放大 | 可编辑 PPTX 放大 |
| --- | --- |
| [![原图标题中的“形成受限”，笔画边缘模糊](docs/images/workflow/source-zoom.png)](docs/images/workflow/source-zoom.png) | [![重绘后相同四个字的笔画边缘](docs/images/workflow/redrawn-zoom.png)](docs/images/workflow/redrawn-zoom.png) |

下面是导出的 PPTX。左上角的「现代分析测试技术」改成了「文献精读」，这一页的 10 个文本框都可以在 PowerPoint 里继续编辑。

[![从可编辑 PPTX 渲染的封面，左上角已换成文献精读](docs/images/workflow/redrawn.png)](docs/images/workflow/redrawn.png)

[原始 PNG](docs/images/dna-cover.png) · [生图提示词和制作过程](docs/image-first.md) · [在 Colab 生成这页 PPTX](https://colab.research.google.com/github/TonnyRG/AI-Text-Sharpener/blob/main/examples/image-to-pptx.ipynb)

## 其他汇报页

| [科研插图](docs/examples.md#插图与双色标注--illustrated-slides) | [图标与分栏](docs/examples.md#图标与分栏--icons-and-columns) | [谱图与正文](docs/examples.md#谱图与正文--spectra-beside-editable-text) |
| --- | --- | --- |
| [![C3aR1 受体与配体](docs/images/cases/cover.jpg)](docs/images/cases/cover.jpg) | [![Shiny-PreADME 五组图标](docs/images/cases/admet.jpg)](docs/images/cases/admet.jpg) | [![DNA i-motif 文献汇报中的实测谱图](docs/images/cases/nmr.jpg)](docs/images/cases/nmr.jpg) |

右边这页保留了论文里的谱图，旁边的说明文字可以单独修改。[更多案例和原文出处](docs/examples.md)

## 快速开始

桌面版支持 PNG、JPG 和图片式 PPTX。中英文识别、字体匹配和背景修复都在本机完成，无需 API Key。上面的 Colab 示例在云端运行，选择「运行全部」即可下载示例 PPTX。私人文件请用桌面版。

### Windows 10 / 11 x64

从 [Releases](https://github.com/TonnyRG/AI-Text-Sharpener/releases) 下载 `AI-Text-Sharpener-Windows-x64.zip`，完整解压后双击 `Start Studio.cmd`。无需另装 Python。详见 [Windows 说明](docs/windows.md)。

### Linux

Studio 0.4.0 已在 Fedora 44 和 Python 3.12 上验证。以下命令适用于 Linux，需要 Git、Python 3.12（含 venv）、fontconfig、浏览器和中英文字体。首次安装需联网。

```bash
git clone https://github.com/TonnyRG/AI-Text-Sharpener.git
cd AI-Text-Sharpener
python3.12 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m ai_text_sharpener.studio
```

### 识别与导出

打开 <http://127.0.0.1:8766>。

1. 拖入图片或 PPTX，点 **识别本页** 或 **批量识别**。
2. 切换 **原图 / 重绘** 对照检查。选中文字框后，可以改字、调字体或拖动位置。
3. 选 **导出 → PPTX → 可编辑文字**，保存后用 PowerPoint 打开。

[![在 Studio 里校对 DNA 数据表的标题和温度符号](docs/images/studio.png)](docs/examples.md)

## 导出格式

| 格式 | 说明 |
| --- | --- |
| PPTX 可编辑文字 | 正文是文本框，背景是图片。换电脑时需要安装相应字体 |
| PPTX 矢量轮廓 | 字形固定，不能直接改字 |
| SVG | 文字转为矢量路径，背景仍是位图 |
| PNG | 按原图分辨率导出 |

## 使用限制

- **文字**　水平排列的中英文效果较稳定。建议用「集中复核」检查错字、间距和位置。严重乱码、弯曲字或复杂纹理可能需要手动修正，也可对单个区域选择「保留原图」。
- **公式**　复杂公式保留为轮廓。可安装可选组件，框选公式后输入 LaTeX。普通扫描不会自动识别公式。
- **幻灯片**　纯图片页直接提取。含图表、形状等对象的复杂页面需要 LibreOffice Impress 和 Poppler，导入时会渲染为静态图片。导出不会恢复可编辑图表或动画。

[完整手册](docs/guide.md)涵盖桌面安装、局部识别、批量复核、公式、快捷键和项目备份。开发者可查看[贡献指南](CONTRIBUTING.md)和[旧版命令行工作流](docs/legacy-workflow.md)。

遇到识别或导出问题，欢迎[提交 Issue](https://github.com/TonnyRG/AI-Text-Sharpener/issues/new/choose)，附上系统版本、操作步骤和脱敏后的局部截图。

[Apache License 2.0](LICENSE) · [验证记录](docs/studio-validation.md)

[![Tests](https://github.com/TonnyRG/AI-Text-Sharpener/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/TonnyRG/AI-Text-Sharpener/actions/workflows/tests.yml)
