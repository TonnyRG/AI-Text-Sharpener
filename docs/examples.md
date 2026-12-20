# 真实幻灯片案例 · Real slides

[中文首页](../README.md) · [English](../README.en.md) · [Run in Colab](https://colab.research.google.com/github/TonnyRG/AI-Text-Sharpener/blob/main/examples/image-to-pptx.ipynb) · [Notebook source](../examples/image-to-pptx.ipynb)

## 中英混排与上标 · Bilingual cover

[原图](images/dna-cover.png)是 DNA i-motif 文献汇报的第一页。封面上有双色标题、两行英文和带重音符号的作者名。下图是汇报者校对后的画布，绿色边框标出可编辑区域。右侧插图仍是原图的一部分。

The presenter reviewed the OCR and typeset “¹H NMR” by hand. The [notebook](../examples/image-to-pptx.ipynb) starts from the same PNG and demonstrates a different edit to the course label. Font choices vary by machine.

![校对后的 DNA i-motif 文献汇报封面](images/dna-reviewed.png)

| 原图 · Original | 手动改字 · Edited |
| --- | --- |
| ![原始两行说明](images/before.png) | ![修改后的两行说明](images/after.png) |

文献 / Paper · [Víšková et al., Nature Communications (2024)](https://doi.org/10.1038/s41467-024-46221-y)

## 表格与温度符号 · A table with mixed units

同一份汇报的第 6 页。识别后，标题改成了问句，表头多出的度数符号也做了校正。这次导出后从 PPTX 读回了 33 个原生文本框。数字和列名可以单独修改，表格底纹和分隔线仍在背景里。

The OCR initially returned “37°℃”. We corrected it to “37℃” and edited the title in a copy of the slide. This export contained 33 text boxes, including individual cell values. The table grid remains part of the background.

![Studio 正在编辑 DNA 数据表上方的标题](images/studio.png)

## 文字与图标 · Text beside icons

技术路线图节选。六组图标下方的标题和说明可以分别修改。下排的流程图用「保留原图」整块保留，灰色虚线标出该区域。

Each column has editable labels. The lower flowchart stays intact as a single image region, shown with a dashed outline.

![从数据清洗到 Shiny 平台的六步流程，图标保持原貌](images/workflow.png)

## 同一行里的多种颜色 · Multiple colors in one line

C3aR1 文献汇报第 9 页的图例。重绘后仍可单独选择词组，调整颜色。图中展示的是校对后的文字部分。

The presenter used different colors for labels in the same sentence. Select a phrase in the text field and right-click to change just that phrase.

<img src="images/colors.png" width="390" alt="C3aR1 图例的局部截图，黄色、深蓝、浅蓝分别标记三个名称">

文献 / Paper · [Functional profiling of the G protein-coupled receptor C3aR1 reveals ligand-mediated biased agonism](https://pmc.ncbi.nlm.nih.gov/articles/PMC10796979/)
