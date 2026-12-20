# 幻灯片编辑实例 · Slide examples

[中文首页](../README.md) · [English](../README.en.md) · [Run in Colab](https://colab.research.google.com/github/TonnyRG/AI-Text-Sharpener/blob/main/examples/image-to-pptx.ipynb) · [Notebook source](../examples/image-to-pptx.ipynb)

以下案例来自三份实际汇报，展示了校对后的结果。绿色边框表示可编辑的文字，灰色虚线框表示保留原图的区域。两种边框都只在编辑器中显示。

These examples come from three presentations reviewed by hand. Green boxes mark editable text. Dashed gray boxes mark regions kept as images. Both appear only in the editor.

## 中英混排与上标 · Bilingual cover

[首页的人工润色版](../README.md)来自下图的工作区。自动重绘时，三行中文标题的字号和字重略有差异，两行英文也使用了不同的字体。校对时，中文标题统一为思源黑体 Bold，英文标题统一为 Open Sans Semibold，并将各行左边缘对齐。

The [manually edited cover](../README.en.md) came from the project shown below. The presenter aligned the text on the left and used Source Han Sans Bold for all three lines of the Chinese heading and Open Sans Semibold for both lines of the English title.

![校对后的 DNA i-motif 文献汇报封面](images/dna-reviewed.png)

除了调整排版，汇报者还将[原图](images/dna-cover.png)中的「研究者用一维氢谱」改为「¹H NMR」，并重新调整了字距。下图展示这处改写的前后对比。

The presenter also shortened “研究者用一维氢谱” to “¹H NMR” and adjusted the spacing. The crops below show that manual edit.

| 原图 · Original | 手动改字 · Edited |
| --- | --- |
| ![原始两行说明](images/before.png) | ![修改后的两行说明](images/after.png) |

文献 / Paper · [Víšková et al., Nature Communications (2024)](https://doi.org/10.1038/s41467-024-46221-y)

## 表格与温度符号 · Table headings and units

在同一份汇报的第 6 页，程序将表头中的「37℃」识别为「37°℃」。选中表头的文字框，删去多余的度数符号，就能校正单位，同时保留表格的底纹和分隔线。

这一页导出了 33 个文本框。表头和单元格中的数值可以单独修改，表格结构仍保留在背景图中。

The table heading was initially read as “37°℃”. Removing the extra degree sign corrected the unit without changing the grid or shading. The exported slide contains 33 text boxes, including individual values and column headings.

![Studio 正在编辑 DNA 数据表上方的标题](images/studio.png)

## 谱图与正文 · Spectra beside editable text

这页需要修改的是谱图旁的文字说明。实验曲线和坐标标签应保留原样，因此只重绘标题和正文。左图显示可编辑范围，右图是隐藏边框后的预览。

Only the title and commentary need editing here. The curves and axis labels stay in the original image. The two views show the same slide with and without the editing outlines.

| 编辑时 · Editor | 隐藏文字框 · Preview |
| --- | --- |
| [![含有文字边框的核磁共振谱图页](images/cases/nmr-boxes.jpg)](images/cases/nmr-boxes.jpg) | [![隐藏文字框后的同一页](images/cases/nmr.jpg)](images/cases/nmr.jpg) |

谱图节选自 [Víšková et al., Nature Communications (2024), Fig. 1d–e](https://doi.org/10.1038/s41467-024-46221-y)，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 引用。汇报页重新排版并添加了中文说明。

## 插图与文字标注 · Illustrated slides

C3aR1 汇报的封面以插图为主，双栏页则用不同颜色的文字标出图中对应的成分。两页都可以保留原有插图，单独修改标题和图注。

The cover and the two-column slide use the same approach. Keep the illustrations intact and edit the headings and captions separately. On the right, the colored names correspond to parts of the diagram.

| 科研封面 · Cover | 双栏图解 · BRET |
| --- | --- |
| [![C3aR1 受体示意图旁有中英文混排的标题和正文](images/cases/cover.jpg)](images/cases/cover.jpg) | [![双栏对比图、希腊字母和局部彩色文字](images/cases/bret.jpg)](images/cases/bret.jpg) |

### 同一行里的多种颜色 · Multiple colors in one line

下面的图例用黄色、深蓝和浅蓝分别标注三个名称。整行换色会丢失这种对应关系。在右侧的文字输入框内选中需要调整的词组，右键设置颜色，即可保留其余文字的配色。

Each color identifies a different label. To correct a single label, select the phrase in the text field and right-click to change its color. The rest of the line keeps its formatting.

<img src="images/colors.png" width="390" alt="C3aR1 图例的局部截图，黄色、深蓝、浅蓝分别标记三个名称">

## 公式与下标 · Equations and subscripts

这页同时包含正文中的 EC₅₀ 和独立的分式。常规识别按普通文字处理，公式需要手动输入 LaTeX。校对时，简单的上下标可以放在正文里，独立的分式可以用「框选公式」单独排版。

导出为可编辑 PPTX 后，正文仍可修改。复杂公式以矢量轮廓保留，修改时需要回到工作区编辑 LaTeX 源码。

This slide contains inline subscripts and separate fractions. Studio reads ordinary text during OCR. Enter LaTeX manually for equations. Complex formulas export as outlines, so revise their source in Studio before exporting again.

[![偏向因子汇报页中的四步公式](images/cases/equations.jpg)](images/cases/equations.jpg)

文献 / Paper · [Functional profiling of the G protein-coupled receptor C3aR1 reveals ligand-mediated biased agonism](https://pmc.ncbi.nlm.nih.gov/articles/PMC10796979/)

## 图标与分栏 · Icons and columns

Shiny‑PreADME 汇报中，左页有五组图标和短标签，右页有三栏模型说明。识别后若同一级标题的字号略有差异，可以多选标题，按其中一处的样式统一字号和字距。仅勾选这两项即可保留各自的字体。

The first slide has five labels under icons. The second has three column headings. If the headings come back at slightly different sizes, select them together and apply the size and spacing of one reference heading. Leave the font unchecked to preserve each typeface.

| 图标旁的缩写 · Short labels | 三栏对照 · Model comparison |
| --- | --- |
| [![ADMET 五组图标和对应文字](images/cases/admet.jpg)](images/cases/admet.jpg) | [![RF、SVM 和 XGBoost 三栏图文布局](images/cases/models.jpg)](images/cases/models.jpg) |

### 保留整块流程图 · Keeping a flowchart intact

这页技术路线图的上半部分需要分别修改六组标题和说明。下方流程图已经定稿，因此选中其中的文字框，选择「保留选中原图」，避免重绘图内的标签。

The six headings and captions at the top remain editable. The lower flowchart was already complete, so its labels and icons were kept together in the original image.

![从数据清洗到 Shiny 平台的六步流程，图标保持原貌](images/workflow.png)
