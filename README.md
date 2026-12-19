# AI Text Sharpener Studio · 文字重绘

**把图片里的字变成 PowerPoint 里能改的文本框。** 导入 AI 生成的幻灯片、截图或图片式 PPTX，在本机识别中英文、匹配字体、擦除旧字，再把校对后的文字放回原位。无需 API Key，处理时图片留在本机。

[English](README.en.md) · [快速开始](#快速开始) · [使用手册](docs/guide.md) · [验证记录](docs/studio-validation.md)

![同一区域从模糊原图到自动重绘，再把“从字形，到排版”改成“从图片，到文字”](docs/images/comparison.png)

这是 Studio 内置的模糊测试页。中间是自动识别和重绘的结果，右侧手动改了三行字。点开查看整页的 [原图](docs/images/original.png)、[自动重绘](docs/images/redrawn.png) 和 [改字结果](docs/images/edited.png)。

## 快速开始

Studio 0.4.0 已在 Fedora 44 和 Python 3.12 上验证。以下命令适用于 Linux，需要 Git、Python 3.12（含 venv）、fontconfig、浏览器和中英文字体。首次安装需联网。

```bash
git clone https://github.com/TonnyRG/AI-Text-Sharpener.git
cd AI-Text-Sharpener
python3.12 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m ai_text_sharpener.studio
```

打开 <http://127.0.0.1:8766>，用内置示例试一次。

1. 点击 **加载测试示例**，再点 **识别本页**。多页文件可用 **批量识别**。
2. 切换 **原图 / 重绘** 对照检查。选中「从字形，到排版」，把它改成「从图片，到文字」，按需调整字体、字距或位置。
3. 点击 **导出…**，选择 **PPTX → 可编辑文字**。用 PowerPoint 打开导出的文件，再试着改一次标题。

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

遇到识别或导出问题，欢迎[提交 Issue](https://github.com/TonnyRG/AI-Text-Sharpener/issues/new)，附上系统版本、操作步骤和脱敏后的局部截图。

[Apache License 2.0](LICENSE)
