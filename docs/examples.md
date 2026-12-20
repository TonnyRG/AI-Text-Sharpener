# 幻灯片编辑实例 · Slide examples

[中文首页](../README.md) · [English](../README.en.md) · [Run in Colab](https://colab.research.google.com/github/TonnyRG/AI-Text-Sharpener/blob/main/examples/image-to-pptx.ipynb) · [Notebook source](../examples/image-to-pptx.ipynb)

这些截图来自三份实际汇报，文字经过人工校对。绿色框表示可以修改的文字，灰色虚线框表示保留原图的区域。导出的幻灯片不显示这些边框。

These slides were reviewed by hand. Green boxes mark editable text. Dashed gray boxes mark areas left as images. The outlines appear only in the editor.

## 插图与双色标注 · Illustrated slides

同一份 C3aR1 汇报的封面和双栏插图页。右图中，文字里的 Gα、Gβγ 和 β-arrestin 2 使用了不同颜色。插图里的标签则可以保留原样。

| 科研封面 · Cover | 双栏图解 · BRET |
| --- | --- |
| [![C3aR1 受体示意图旁有中英文混排的标题和正文](images/cases/cover.jpg)](images/cases/cover.jpg) | [![双栏对比图、希腊字母和局部彩色文字](images/cases/bret.jpg)](images/cases/bret.jpg) |

## 公式与下标 · Equations and subscripts

同一页有 EC₅₀、分式、上下标和不同颜色的数值。这里展示的是校对后的排版。Studio 支持手动输入 LaTeX，复杂公式在可编辑 PPTX 中保留为矢量轮廓。

This example includes manually typeset formulas. Complex equations export as outlines even when the surrounding text is editable.

[![偏向因子汇报页中的四步公式](images/cases/equations.jpg)](images/cases/equations.jpg)

文献 / Paper · [Functional profiling of the G protein-coupled receptor C3aR1 reveals ligand-mediated biased agonism](https://pmc.ncbi.nlm.nih.gov/articles/PMC10796979/)

## 图标与分栏 · Icons and columns

Shiny‑PreADME 演示文稿节选。左页按图标排列五组短标签，右页把三组模型说明排成等宽栏。两个例子都能在保留图标的同时调整下方的文字。

| 图标旁的缩写 · Short labels | 三栏对照 · Model comparison |
| --- | --- |
| [![ADMET 五组图标和对应文字](images/cases/admet.jpg)](images/cases/admet.jpg) | [![RF、SVM 和 XGBoost 三栏图文布局](images/cases/models.jpg)](images/cases/models.jpg) |

## 谱图与正文 · Spectra beside editable text

在左侧校对文字时，右侧曲线可以保留为图片。对照下方两张截图，查看哪些区域有文字框。

The left panel shows the editor’s text regions. The right panel shows the same slide with the boxes hidden. Spectrum traces remain pixels.

| 编辑时 · Editor | 隐藏文字框 · Preview |
| --- | --- |
| [![含有文字边框的核磁共振谱图页](images/cases/nmr-boxes.jpg)](images/cases/nmr-boxes.jpg) | [![隐藏文字框后的同一页](images/cases/nmr.jpg)](images/cases/nmr.jpg) |

谱图节选自 [Víšková et al., Nature Communications (2024), Fig. 1d–e](https://doi.org/10.1038/s41467-024-46221-y)，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 引用。汇报页重新排版并添加了中文说明。

## 中英混排与上标 · Bilingual cover

[原图](images/dna-cover.png)是 DNA i-motif 文献汇报的第一页。封面上有双色标题、两行英文和带重音符号的作者名。下图是汇报者校对后的画布，绿色边框标出可编辑区域。右侧插图仍是原图的一部分。

The presenter reviewed the OCR and typeset “¹H NMR” by hand. The [notebook](../examples/image-to-pptx.ipynb) starts from the same PNG and demonstrates a different edit to the course label. Font choices vary by machine.

![校对后的 DNA i-motif 文献汇报封面](images/dna-reviewed.png)

| 原图 · Original | 手动改字 · Edited |
| --- | --- |
| ![原始两行说明](images/before.png) | ![修改后的两行说明](images/after.png) |

文献 / Paper · [Víšková et al., Nature Communications (2024)](https://doi.org/10.1038/s41467-024-46221-y)

## 表格与温度符号 · A table with mixed units

第 6 页的表头被识别成了「37°℃」。校对时删去多余的度数符号，改回「37℃」，同时把标题改成了问句。导出的这一页有 33 个文本框。数字和列名可以单独修改，表格底纹和分隔线仍在背景里。

The corrected slide reads “37℃” in place of the OCR result “37°℃” and has a revised title. This export contained 33 text boxes, including individual cell values. The table grid remains part of the background.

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
