# AI Text Sharpener · 用 AI 画幻灯片，在 PowerPoint 里改字

[English](README.en.md) · [生图提示词与教程](docs/image-first.md) · [Windows 便携版](https://github.com/TonnyRG/AI-Text-Sharpener/releases) · [Linux 安装](#linux) · [在线试用](https://colab.research.google.com/github/TonnyRG/AI-Text-Sharpener/blob/main/examples/image-to-pptx.ipynb) · [使用手册](docs/guide.md)

做一页带插图的 PPT，可以让 AI 直接生成文本框和形状，也可以让生图模型把**插图、文字和版式一起画成一张图**。喜欢第二种效果，又想在 PowerPoint 里改字？用 AI Text Sharpener 把图片转成可编辑的 PPT，原来的插图留在背景里。

## 同一份文案，两种做法

| 直接生成 PPTX | 让 AI 画整页 |
| --- | --- |
| [<img src="docs/images/workflow/native.png" width="480" alt="原生 PPTX 封面，右边的细胞由几何形状组成">](docs/images/workflow/native.png) | [<img src="docs/images/dna-cover.png" width="480" alt="整页生图封面，细胞膜延伸到页边，折叠的 DNA 与细胞器融入同一幅插图">](docs/images/dna-cover.png) |
| 文字和示意图都能单独调整 | 插图可以铺满画面，但整页只能作为一张图选中 |

两版都用深蓝标题、绿色重点和左文右图。左边是用 PptxGenJS 为这次对照制作的原生版，右边是实际文献汇报用过的 PNG。点开看右侧的细胞膜、细胞器和 DNA 折叠细节。

## 整页生图还能用在哪些地方？

| [科研插图](docs/examples.md#插图与双色标注--illustrated-slides) | [图标与分栏](docs/examples.md#图标与分栏--icons-and-columns) | [谱图与正文](docs/examples.md#谱图与正文--spectra-beside-editable-text) |
| --- | --- | --- |
| [![C3aR1 受体与配体](docs/images/cases/cover.jpg)](docs/images/cases/cover.jpg) | [![Shiny-PreADME 五组图标](docs/images/cases/admet.jpg)](docs/images/cases/admet.jpg) | [![DNA i-motif 文献汇报中的实测谱图](docs/images/cases/nmr.jpg)](docs/images/cases/nmr.jpg) |

这些是[真实汇报校对后的页面](docs/examples.md)。右图保留了论文原始谱图，只有旁边的说明文字需要改。

## 如果明天要换个课名呢？

一张 PNG 放大后，笔画边缘会发虚。要把「现代分析测试技术」换成「文献精读」，哪怕只改一个错字，也得先处理旧字下面的背景。

把这张图拖进 **Studio**，它会在本机识别中英文、匹配字体、擦除旧字，再把文字放回原位。这次我们指定替换了课程名，导出的 PPTX 里有 **10 个原生文本框**，右侧插图仍在背景里。

| 原图放大 | 可编辑 PPTX 放大 |
| --- | --- |
| [![原图标题中的“形成受限”，笔画边缘模糊](docs/images/workflow/source-zoom.png)](docs/images/workflow/source-zoom.png) | [![重绘后相同四个字的笔画边缘](docs/images/workflow/redrawn-zoom.png)](docs/images/workflow/redrawn-zoom.png) |

[![从可编辑 PPTX 实际渲染的封面，左上角已换成文献精读](docs/images/workflow/redrawn.png)](docs/images/workflow/redrawn.png)

**自己试一次**　[在 Google Colab 打开示例](https://colab.research.google.com/github/TonnyRG/AI-Text-Sharpener/blob/main/examples/image-to-pptx.ipynb)，选择「运行全部」。下载后在 PowerPoint 里点一下「文献精读」，试着改成「组会汇报」。云端示例只用[公开原图](docs/images/dna-cover.png)，私人文件请用本机版，无需 API Key。

[从零制作一套幻灯片，含可复制的生图提示词、校对方法和对比说明 →](docs/image-first.md)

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

[![Tests](https://github.com/TonnyRG/AI-Text-Sharpener/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/TonnyRG/AI-Text-Sharpener/actions/workflows/tests.yml)
