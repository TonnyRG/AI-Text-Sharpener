# Draw the whole slide, then edit its text in PowerPoint

[Home](../README.en.md) · [简体中文](image-first.md) · [Source PNG](https://raw.githubusercontent.com/TonnyRG/AI-Text-Sharpener/main/docs/images/dna-cover.png) · [Run in Colab](https://colab.research.google.com/github/TonnyRG/AI-Text-Sharpener/blob/main/examples/image-to-pptx.ipynb)

Try changing the course name on this journal club cover without disturbing the cell illustration. If you already have a slide image, [start at step 3](#studio).

## 1. Decide what the slide should say

Write the title, supporting lines and exact numbers first. A full-slide image works well for a cover, concept diagram or illustrated process. Keep charts that need frequent data updates in PowerPoint.

This slide gives the main finding three lines, includes the English paper title and source, and leaves the right half for a single illustration.

[![Original journal club cover](images/dna-cover.png)](images/dna-cover.png)

## 2. Generate a landscape image

Use an image generator for this step. Studio starts with the resulting image. This sample prompt adapts the cover for an English-language talk. Replace the copy with your own. Layout and lettering will vary.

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

For experimental results, leave space and insert the actual plot in PowerPoint after export. If the real plot is already in your image, preserve those pixels. Check citations and scientific illustrations against the [paper](https://doi.org/10.1038/s41467-024-46221-y).

<a id="studio"></a>

## 3. Recognize and review the text

1. [Launch Studio](../README.en.md#quick-start), drag in the [original bilingual PNG](images/dna-cover.png) and click **识别本页** (recognize this page).
2. Switch to **重绘** (redrawn). Select the green course label at the top left. In **文字内容** (text), replace “现代分析测试技术” with “文献精读”. Hold the comparison button to check for traces of the old text.
3. Check names, units, capitalization and the DOI against the source. The green outlines only appear while editing. The screenshot below shows a separate edit to the same slide, replacing a phrase with “¹H NMR”.
4. Select **保留原图** to preserve labels inside an illustration. Use **框选识别** to pick up a missed line. After changing fonts, check that each line still fits.

[![Green text boxes on the left, intact artwork on the right](images/dna-reviewed.png)](examples.md)

## 4. Test the exported file

Choose **导出 → 当前页 → PPTX → 可编辑文字** (export current page with editable text). Open the new file in PowerPoint. Click “文献精读”, type “Journal Club”, save and reopen it.

If you can only select a picture, check that you opened the new file, that the label was enabled for redrawing and that you chose editable text. If the layout shifts on another computer, check the installed fonts. Save a separate outlined copy when appearance matters more than further editing.

## 5. Process the rest of the deck

Use **＋** below a thumbnail to insert more images. Drag to reorder them or import an image-based PPTX. Choose **批量识别 → 仅处理未完成页面** to skip pages you already reviewed. Open **集中复核** to find flagged regions, check key numbers on each slide, then choose **导出 → 全部页面 → PPTX → 可编辑文字** to export all pages.

[Explore real slides](examples.md) · [Studio manual in Chinese](guide.md)

## How we made the comparisons

- **Layout.** We built the left cover with PptxGenJS text boxes and geometric shapes using the same copy, colors and two-column layout as the existing AI image. The artwork differs. This example illustrates two workflows.
- **Lettering.** We placed the same 3200 × 1800 PNG in a single-picture deck and processed it in Studio for the editable deck. We exported both to PDF with lossless image compression in LibreOffice Impress and rendered the same area at 600 dpi. Neither detail received extra sharpening.
- **Editability.** We ran the [notebook’s](../examples/image-to-pptx.ipynb) recognition and export steps locally, supplied the new course label and read back 10 text boxes from the PPTX. The preview is a LibreOffice render. Fonts, OCR and layout may vary on other systems.
