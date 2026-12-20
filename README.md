# AI Text Sharpener · 图片转可编辑 PPT

**Turn screenshots and AI-generated slides into editable PowerPoint text boxes.** [English](README.en.md)

把一整张幻灯片图片拖进 Studio，识别中英文、匹配字体、擦掉旧字，再导出能在 PowerPoint 里逐行修改的 PPTX。支持 PNG、JPG 和图片式 PPTX。桌面版在本机运行，无需 API Key。

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/TonnyRG/AI-Text-Sharpener/blob/main/examples/image-to-pptx.ipynb)
[![Tests](https://github.com/TonnyRG/AI-Text-Sharpener/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/TonnyRG/AI-Text-Sharpener/actions/workflows/tests.yml)

[Windows 便携版](https://github.com/TonnyRG/AI-Text-Sharpener/releases) · [使用说明](docs/windows.md) · [Linux 安装](#linux) · [真实案例](docs/examples.md) · [使用手册](docs/guide.md) · [反馈问题](https://github.com/TonnyRG/AI-Text-Sharpener/issues/new/choose)

[![文献汇报封面在 Studio 中的重绘效果，十个绿色框对应可单独调整的文字区域，右侧插图保留](docs/images/dna-reviewed.png)](docs/examples.md)

这张文献汇报封面原本是[一张 PNG](docs/images/dna-cover.png)。绿色框只在编辑时显示。下面两张截图来自同一个位置，汇报者把「研究者用一维氢谱」改成了「¹H NMR」。

| 原图 | 重绘后手动改字 |
| --- | --- |
| ![原图中的研究者用一维氢谱](docs/images/before.png) | ![改为带上标的 ¹H NMR](docs/images/after.png) |

**想试着改一次？** 用 [Google Colab 运行示例](https://colab.research.google.com/github/TonnyRG/AI-Text-Sharpener/blob/main/examples/image-to-pptx.ipynb)，选择「运行全部」。它会在云端识别这张公开封面，把左上角的课程名换成「文献精读」，并下载 PPTX。用 PowerPoint 选中课程名，就能继续改。处理私人文件请用本机版。

## 更多真实案例

| [科研插图](docs/examples.md#插图与双色标注--illustrated-slides) | [图标与分栏](docs/examples.md#图标与分栏--icons-and-columns) | [谱图与正文](docs/examples.md#谱图与正文--spectra-beside-editable-text) |
| --- | --- | --- |
| [![C3aR1](docs/images/cases/cover.jpg)](docs/images/cases/cover.jpg) | [![ADMET](docs/images/cases/admet.jpg)](docs/images/cases/admet.jpg) | [![DNA NMR](docs/images/cases/nmr.jpg)](docs/images/cases/nmr.jpg) |

[查看全部案例和编辑前后的对比](docs/examples.md)

## 快速开始

**Windows 10 / 11 x64**　从 [Releases](https://github.com/TonnyRG/AI-Text-Sharpener/releases) 下载 `AI-Text-Sharpener-Windows-x64.zip`，完整解压后双击 `Start Studio.cmd`。无需另装 Python。详见 [Windows 说明](docs/windows.md)。

### Linux

Studio 0.4.0 已在 Fedora 44 和 Python 3.12 上验证。以下命令适用于 Linux，需要 Git、Python 3.12（含 venv）、fontconfig、浏览器和中英文字体。首次安装需联网。

```bash
git clone https://github.com/TonnyRG/AI-Text-Sharpener.git
cd AI-Text-Sharpener
python3.12 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m ai_text_sharpener.studio
```

打开 <http://127.0.0.1:8766>，可直接用上面的[封面原图](docs/images/dna-cover.png)试一次。

1. 拖入封面原图，再点 **识别本页**。多页文件可用 **批量识别**。
2. 切换 **原图 / 重绘** 对照检查。选中「现代分析测试技术」，把它改成「文献精读」，按需调整字体、字距或位置。
3. 点击 **导出…**，选择 **PPTX → 可编辑文字**。用 PowerPoint 打开导出的文件，再试着改一次课程名。

[![在 Studio 里校对 DNA 数据表的标题和温度符号](docs/images/studio.png)](docs/examples.md)

## 选择导出格式

| 你想做什么 | 选择 | 导出后可以得到什么 |
| --- | --- | --- |
| 继续在 PowerPoint 改字 | PPTX 可编辑文字 | 普通正文为原生文本框，背景为图片。接收方需要相应字体 |
| 在不同电脑上保持字形 | PPTX 矢量轮廓 | 重绘文字转成轮廓，无法直接改字 |
| 放大使用或嵌入网页 | SVG | 文字为矢量路径，背景保留位图 |
| 直接分享图片 | PNG | 原图分辨率的无损位图 |

## 哪些内容需要检查？

- **文字**　水平排列的中英文效果较稳定。建议用「集中复核」检查错字、间距和位置。严重乱码、弯曲字或复杂纹理可能需要手动修正，也可对单个区域选择「保留原图」。
- **公式**　复杂公式保留为轮廓。可安装可选组件，框选公式后输入 LaTeX。普通扫描不会自动识别公式。
- **幻灯片**　纯图片页直接提取。含图表、形状等对象的复杂页面需要 LibreOffice Impress 和 Poppler，导入时会渲染为静态图片。导出不会恢复可编辑图表或动画。

[完整手册](docs/guide.md)涵盖桌面安装、局部识别、批量复核、公式、快捷键和项目备份。开发者可查看[贡献指南](CONTRIBUTING.md)和[旧版命令行工作流](docs/legacy-workflow.md)。

遇到识别或导出问题，欢迎[提交 Issue](https://github.com/TonnyRG/AI-Text-Sharpener/issues/new/choose)，附上系统版本、操作步骤和脱敏后的局部截图。

如果它帮你省下了重新排版的时间，欢迎在 [GitHub](https://github.com/TonnyRG/AI-Text-Sharpener) 点个 Star。

[Apache License 2.0](LICENSE) · [验证记录](docs/studio-validation.md)
