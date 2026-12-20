# Making a journal club slide with an image generator

[Home](../README.en.md) · [简体中文](image-first.md) · [Source PNG](https://raw.githubusercontent.com/TonnyRG/AI-Text-Sharpener/main/docs/images/dna-cover.png) · [Run in Colab](https://colab.research.google.com/github/TonnyRG/AI-Text-Sharpener/blob/main/examples/image-to-pptx.ipynb)

This journal club cover combines a bilingual title, a citation and a cell illustration. PowerPoint text boxes make the wording easy to revise, but drawing a cell membrane, organelles and folded DNA from basic shapes takes time.

An image generator can compose the entire cover in one pass. The text then becomes part of the picture. This tutorial shows how to turn it back into PowerPoint text boxes while keeping the illustration intact.

| PowerPoint shapes and text boxes | Full slide from an image generator |
| --- | --- |
| [<img src="images/workflow/native.png" width="480" alt="A cell built from PowerPoint shapes">](images/workflow/native.png) | [<img src="images/dna-cover.png" width="480" alt="A bilingual cover with a detailed cell illustration">](images/dna-cover.png) |

These are two ways of making the cover. AI wrote PptxGenJS code to create the slide on the left using the wording, colors and layout of the image on the right. The steps below use the right image.

If you already have an image, PDF or image-based PPTX, [skip to step 3](#studio).

## 1. Plan the content and layout

The Chinese headline summarizes the paper’s main finding. The original English title, a short description of the method and a citation appear below it. Keeping the text on the left leaves room for the illustration and reduces the risk of disturbing fine details when removing the original lettering.

## 2. Generate the cover

Give the image model the layout instructions and the exact text together. This prompt uses the bilingual wording from the sample. The generated artwork will vary.

```text
Draw one complete 16:9 presentation cover as a single landscape image.
Show the slide edge to edge, straight on, without a device frame, watermark or page number.

Use a white background. Keep the left half clear for text. On the right, draw
a mint-green cell extending beyond the edge of the page, with a folded DNA
strand in the center and a few organelles around it. Keep the art clear of the text.
Use a bold navy title. Highlight “DNA i-motif” and the course label in teal.
Set the following lines exactly as written. Add no other text.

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

Save the original PNG. To follow the remaining steps with the exact same image, [download the sample cover](https://raw.githubusercontent.com/TonnyRG/AI-Text-Sharpener/main/docs/images/dna-cover.png).

For slides with experimental data, leave space for the original plots and insert them in PowerPoint after export. Check illustrations and citations against the [paper](https://doi.org/10.1038/s41467-024-46221-y).

<a id="studio"></a>

## 3. Recognize and review the text

1. [Launch Studio](../README.en.md#quick-start), drag in the cover and choose **识别本页** (recognize this page). Switch to **重绘** to see the editable regions outlined in green.
2. Select the green course name at the top left. In **文字编辑 → 内容**, replace “现代分析测试技术” with “文献精读”. The new label is shorter, so check the space after it for traces of the original lettering.
3. Hold the comparison button next to **重绘** to see the original image. Release it to review your changes. Check author names, accents, temperatures and the DOI against the paper.
4. Use **框选识别** to scan a missed line. To keep a label inside the illustration unchanged, select its box and choose **保留原图**.

### Match the styles of related lines

In the [automatic export](../README.en.md), Studio chose Montserrat for the first line of the English title and Calibri for the second. Shift-click both boxes and use **批量字体与样式** to set the same font, size and spacing. To copy just the size and spacing from one line, check only those two properties under **统一属性**.

The screenshot shows the presenter’s earlier project. The Chinese title uses Source Han Sans Bold and the English title uses Open Sans Semibold. This version keeps the original course name and uses “¹H NMR” in the body text.

[![Green text boxes on the left, intact artwork on the right](images/dna-reviewed.png)](examples.md)

## 4. Export and check the PPTX

Choose **导出 → 当前页 → PPTX → 可编辑文字**. Open the new file in PowerPoint and confirm that you can edit the course label or English title independently. The green outlines only appear in Studio.

If the label remains part of the picture, check whether **保留原图** is active for that region. If the letters stay sharp but you cannot type over them, check whether you exported outlines (**矢量轮廓**). Return to the project and export again with editable text (**可编辑文字**).

## 5. Process the rest of the deck

For a consistent look, reuse the palette and illustration style across slides. Save the images in order as `01.png`, `02.png`, `03.png`. You can also import an image-based PPTX directly.

1. Click **＋** below the current thumbnail to insert more pages. Drag the thumbnails to reorder them.
2. To keep the edits on your cover, choose **批量识别 → 仅处理未完成页面**. Rescanning every page replaces manual changes.
3. Open **集中复核** to inspect overlaps, text outside the slide and uncertain readings. Check the important numbers on every page.
4. Choose **导出 → 全部页面 → PPTX → 可编辑文字** to save the entire deck.

## How the README images were made

The automatic and manually edited versions use the same 3200 × 1800 PNG. The automatic example was scanned and exported in Studio 0.5.0 with no manual corrections. The reviewed example came from the presenter’s earlier project. Both files were exported with editable text and contain 10 text boxes each.

The English close-ups compare these two exports. The Chinese title close-ups compare a slide containing the original PNG with the automatic export. LibreOffice Impress exported each file to PDF with lossless image compression. Matching regions were rendered at 216 dpi for the English title and 600 dpi for the Chinese title, without additional sharpening.

### A separate example of changing the course name

The [Colab notebook](../examples/image-to-pptx.ipynb) demonstrates the course name edit in step 3. This earlier local run of the sample code shows “文献精读” at the top left. It is a separate export from the two shown in the README.

[![The course name changed to 文献精读](images/workflow/redrawn.png)](images/workflow/redrawn.png)

[More examples](examples.md) · [Studio manual in Chinese](guide.md)
