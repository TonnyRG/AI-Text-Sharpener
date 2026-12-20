# 用 AI 生图制作文献汇报 PPT

[返回首页](../README.md) · [English](image-first.en.md) · [下载示例原图](https://raw.githubusercontent.com/TonnyRG/AI-Text-Sharpener/main/docs/images/dna-cover.png) · [在线运行示例](https://colab.research.google.com/github/TonnyRG/AI-Text-Sharpener/blob/main/examples/image-to-pptx.ipynb)

这页文献汇报封面需要一幅细胞插图。用 PPT 自带的形状，可以画出细胞膜和折叠的 DNA。要把细胞器、线条和阴影也画出来，就得逐个调整。用生图模型可以把插图和文字一起画好，再用 AI Text Sharpener 把字换成可编辑的文本框。

| 用 PPT 形状和文本框复刻 | 用生图模型生成整页 |
| --- | --- |
| [<img src="images/workflow/native.png" width="480" alt="用几何形状绘制细胞和 DNA 的封面">](images/workflow/native.png) | [<img src="images/dna-cover.png" width="480" alt="生图模型绘制的细胞插图和中英文标题">](images/dna-cover.png) |

左图用 PptxGenJS 复刻了右图的文字、配色和布局，方便比较两种做法。教程以右图为例。已有图片、PDF 或图片式 PPTX，可以直接[跳到第 3 步](#studio)。

## 1. 整理每页的文字

这页的中文标题写的是论文结论，下面附英文原题和出处。左边的文字比较多，右边就只放一幅细胞示意图。

## 2. 生成封面

在常用的生图工具里生成整页图片，保存为 PNG。下面的提示词是照着这页整理的，实际生成的图会有差别。

```text
请画一张 16:9 横版文献汇报封面，直接输出一张完整的幻灯片图片。
画面铺满四边，正视视角，不要投影幕、电脑边框、页码或水印。

白色背景，左半页排文字，右半页画一幅浅薄荷绿色的细胞示意图。
细胞膜延伸到页面边缘，中央突出折叠的 DNA，周围点缀少量细胞器。
文字区保持浅色、干净，插图不要压到文字。标题用深蓝色粗体，
DNA i-motif 和课程名用青绿色。下列文字逐行排版，不要增删。

现代分析测试技术

细胞内核磁共振研究揭示
人源活细胞中 DNA i-motif
结构的形成受限

In-cell NMR suggests that DNA i-motif levels
are strongly depleted in living human cells

研究者用一维氢谱追踪五种 DNA 模型，
比较它们在 37 ℃ 活细胞中的折叠状态。

Pavlína Víšková et al.   Nature Communications 15, 1992 (2024)
DOI 10.1038/s41467-024-46221-y
```

做整套汇报时，每次生成一页，沿用封面的配色和画风。按页码存成 `01.png`、`02.png`、`03.png`，方便导入后核对顺序。

涉及实验数据的页面，建议在提示词里写明图表位置要留白，导出后再用 PowerPoint 插入原始图表。引用和示意图也要对照[论文](https://doi.org/10.1038/s41467-024-46221-y)核实。

<a id="studio"></a>

## 3. 识别、改字、校对

1. [启动本机 Studio](../README.md#快速开始)，拖入[原图](images/dna-cover.png)，点击 **识别本页**。
2. 切到 **重绘**，点击左上角的绿色课程名，在右侧 **文字内容** 中输入「文献精读」。按住对比按钮看原图，检查旧字有没有残留。
3. 对照原文检查人名、温度、英文大小写和 DOI。换过字体的行也要看一下有没有超出边界。
4. 插图里的标注无需改动时，选中对应的框，点 **保留原图**。漏掉的行可以用 **框选识别** 补上。

下图是同一页的另一处修改，正文里的「研究者用一维氢谱」换成了「¹H NMR」。绿色边框只在编辑时显示。

[![编辑画布中，左侧文字有绿色框，右侧插图保持原样](images/dna-reviewed.png)](examples.md)

## 4. 导出可编辑的 PPTX

选 **导出 → 当前页 → PPTX → 可编辑文字**。用 PowerPoint 打开新文件，点击左上角的「文献精读」就可以继续改字。

如果只能选中图片，检查该区域是否选了「保留原图」，以及导出时是否选了「矢量轮廓」。换电脑后字形有变化，先检查两台电脑的字体是否一致。如果只用来放映，也可以另存一份轮廓版。

## 5. 批量处理

1. 点左侧缩略图下方的 **＋** 插入后续图片，拖动缩略图调整顺序。已有图片式 PPTX 可以直接导入。
2. 选 **批量识别 → 仅处理未完成页面**，跳过已经校对的页面。
3. 在 **集中复核** 里检查标出的区域，再逐页核对关键数字。
4. 选 **导出 → 全部页面 → PPTX → 可编辑文字**。

[更多案例](examples.md) · [局部修改、批量对齐与项目备份](guide.md)

## 首页的文字放大图是怎么做的？

放大图取自两份 PPTX。一份直接放入 3200 × 1800 的原图，另一份在本机运行[示例代码](../examples/image-to-pptx.ipynb)，改了课程名，导出后读回 10 个文本框。两份都用 LibreOffice Impress 无损导出 PDF，再以 600 dpi 渲染同一区域，未额外锐化。不同电脑上的字体和排版可能略有差异。
