# Making a journal club slide with an image generator

[Home](../README.en.md) · [简体中文](image-first.md) · [Source PNG](https://raw.githubusercontent.com/TonnyRG/AI-Text-Sharpener/main/docs/images/dna-cover.png) · [Run in Colab](https://colab.research.google.com/github/TonnyRG/AI-Text-Sharpener/blob/main/examples/image-to-pptx.ipynb)

For this journal club cover, the illustration needs a cell membrane, a folded strand of DNA and several organelles. Drawing each element in PowerPoint takes time. An image model can draw the whole scene and lay out the text in one pass. AI Text Sharpener then turns the lettering into editable text boxes.

| PowerPoint shapes and text boxes | Full slide from an image generator |
| --- | --- |
| [<img src="images/workflow/native.png" width="480" alt="A cell built from PowerPoint shapes">](images/workflow/native.png) | [<img src="images/dna-cover.png" width="480" alt="A bilingual cover with a detailed cell illustration">](images/dna-cover.png) |

The left slide is a PptxGenJS recreation of the image on the right, using the same text, colors and layout. This tutorial uses the right image. Already have an image, PDF or image-based PPTX? [Skip to step 3](#studio).

## 1. Prepare the text

The Chinese headline summarizes the paper’s main finding. The English title and citation appear below it, leaving the right half of the slide for the cell illustration.

## 2. Generate a landscape image

Use your preferred image generator and save the result as a PNG. This prompt adapts the bilingual cover for a talk in English.

```text
Draw one complete 16:9 presentation cover as a single landscape image.
Show the slide edge to edge, straight on, without a device frame, watermark or page number.

Use a white background. Keep the left half clear for text. On the right, draw
a mint-green cell extending beyond the edge of the page, with a folded DNA
strand in the center and a few organelles around it. Keep the art clear of the text.
Use a bold navy title. Highlight “DNA i-motif” and the course label in teal.
Set the following lines exactly as written. Add no other text.

Modern Analytical Techniques

In-cell NMR suggests that
DNA i-motif levels are strongly
depleted in living human cells

The study followed five DNA models
in living cells at 37 °C.

Pavlína Víšková et al.   Nature Communications 15, 1992 (2024)
DOI 10.1038/s41467-024-46221-y
```

Save the original PNG. For a deck, reuse the palette and illustration style across prompts, generate one page at a time and number the files `01.png`, `02.png`, `03.png`.

For experimental results, leave space and insert the actual plot in PowerPoint after export. If the image already contains the original plot, use **保留原图** in Studio to leave it intact. Check citations and scientific illustrations against the [paper](https://doi.org/10.1038/s41467-024-46221-y).

<a id="studio"></a>

## 3. Recognize and review the text

1. [Launch Studio](../README.en.md#quick-start), drag in the [original bilingual PNG](images/dna-cover.png) and click **识别本页** (recognize this page).
2. Switch to **重绘** (redrawn). Select the green course label at the top left. In **文字内容** (text), replace “现代分析测试技术” with “文献精读”. Hold the comparison button to check for traces of the old text.
3. Check names, units, capitalization and the DOI against the source. If you changed a font, check the line still fits.
4. Select **保留原图** to preserve labels inside an illustration. Use **框选识别** to pick up a missed line.

The screenshot shows a separate edit to the same cover. “¹H NMR” replaces a phrase in the body text. The green outlines only appear in the editor.

[![Green text boxes on the left, intact artwork on the right](images/dna-reviewed.png)](examples.md)

## 4. Export an editable PPTX

Choose **导出 → 当前页 → PPTX → 可编辑文字** (export current page with editable text). Open the new file in PowerPoint and click “文献精读” to edit the course name.

If PowerPoint selects only a picture, check whether you kept the original pixels or exported outlines. If the layout shifts on another computer, compare the installed fonts. An outlined copy keeps the lettering fixed for presentations.

## 5. Batch processing

1. Click **＋** below a thumbnail to insert more images. Drag to reorder them. You can also import an image-based PPTX directly.
2. Choose **批量识别 → 仅处理未完成页面** to skip pages you already reviewed.
3. Open **集中复核** to inspect flagged regions, then check key numbers on each slide.
4. Choose **导出 → 全部页面 → PPTX → 可编辑文字** to export all pages.

[Explore real slides](examples.md) · [Studio manual in Chinese](guide.md)

## How the README close-ups were made

For the close-ups, one PPTX contains the original 3200 × 1800 PNG. The other comes from running the [sample code](../examples/image-to-pptx.ipynb) locally and changing the course name. The exported file contained 10 text boxes. Both slides were exported to PDF with lossless image compression in LibreOffice Impress. The same area was rendered at 600 dpi without extra sharpening. Fonts and layout can vary across systems.
