# AI Text Sharpener

**把幻灯片图片里的文字转成可编辑的 PowerPoint 文本框。**

用生图模型做 PPT，标题和正文也会被画进图片里。即使只改一个错字，也得动手修图。AI Text Sharpener 可以保留原有的插图和版式，把文字逐行重绘。导出后，标题、正文和图注可以在 PowerPoint 里单独修改，放大时依然清晰。

[Windows 下载](https://github.com/TonnyRG/AI-Text-Sharpener/releases) · [Linux 安装](#linux) · [快速开始](#快速开始) · [使用手册](docs/guide.md) · [English](README.en.md)

## 为什么让 AI 画一整页幻灯片？

让 AI 直接生成 PPTX，文本框、图形和箭头都方便调整。但如果一页幻灯片要靠插图讲清楚，光有这些元素往往还不够。

以下面第一组封面为例。左图用几个椭圆和箭头交代了分子之间的关系。要让观众看清两种配体各自的形态，以及受体怎样嵌在细胞膜里，一幅专门绘制的插图就更直观。

做这类页面时，可以把文案、配图要求和配色一起交给生图模型，请它**直接画一张完整的 16∶9 幻灯片**。有了完整的文案，模型在画图时就能考虑到文字需要多少空间。

| AI 直接制作 PPT | AI 整页生图 |
| --- | --- |
| [<img src="docs/images/workflow/receptor-direct.png" width="480" alt="受体示意图用椭圆、矩形和箭头表示分子间的关系">](docs/images/workflow/receptor-direct.png) | [<img src="docs/images/workflow/receptor-image.png" width="480" alt="整页生图展示配体、跨膜受体和膜下蛋白的不同形态">](docs/images/workflow/receptor-image.png) |
| [<img src="docs/images/workflow/route-direct.png" width="480" alt="技术路线用编号和箭头串起六个步骤">](docs/images/workflow/route-direct.png) | [<img src="docs/images/workflow/route-image.png" width="480" alt="技术路线中每一步都有对应的图标">](docs/images/workflow/route-image.png) |
| [<img src="docs/images/workflow/native.png" width="480" alt="用圆形和线条绘制细胞与折叠的 DNA">](docs/images/workflow/native.png) | [<img src="docs/images/dna-cover.png" width="480" alt="细胞插图中可以看到细胞膜、细胞器和折叠的 DNA">](docs/images/dna-cover.png) |

第二组的技术路线图里，六个步骤各有一幅配图。漏斗表示特征选择，放大镜和柱状图表示模型筛选。整页一起画，省去了逐个寻找风格相近的图标、改色和调整大小的工夫。

第三组的 DNA 封面更能看出图文一起排的好处。中文标题占三行，英文标题又占两行。右图让一部分细胞膜延伸到画面之外，左边放得下长标题，右边的 DNA 也足够大，能看清折叠的细节。

<details>
<summary>再看两组对照 · BRET 双栏图解和 ADMET 五组图标</summary>

| AI 直接制作 PPT | AI 整页生图 |
| --- | --- |
| [<img src="docs/images/workflow/bret-direct.png" width="480" alt="用几何形状表示两种 BRET 检测中的标签位置">](docs/images/workflow/bret-direct.png) | [<img src="docs/images/workflow/bret-image.png" width="480" alt="用分子插图和发光标记展示两种 BRET 检测">](docs/images/workflow/bret-image.png) |
| [<img src="docs/images/workflow/admet-direct.png" width="480" alt="用五个首字母表示 ADMET 的五项性质">](docs/images/workflow/admet-direct.png) | [<img src="docs/images/workflow/admet-image.png" width="480" alt="五个首字母分别配有对应图标">](docs/images/workflow/admet-image.png) |

</details>

*右栏选自用生图模型制作的汇报。左栏由 AI 参照右栏的内容和布局，用 PptxGenJS 和 PowerPoint 原生形状制作。*

## 画面选好了，文字还要改

[这张 DNA 封面](docs/images/dna-cover.png)定稿前，汇报者把「研究者用一维氢谱」改成了「¹H NMR」。

只改几个字，重新生图却可能连插图也一起改掉。用 OCR 可以读出整句话，但原字还留在图片上。换成更短的缩写，得先擦掉旧字、补好背景，再找到相近的字体，把缩写和后半句一起排回去。

AI Text Sharpener 识别出一行文字后，会用本机安装的多款字体分别试排。程序对照原图比较字形、笔画粗细和整行宽度，匹配字体、字重、字号和字距，再擦除原字、修复背景，把文字排回原处。

这张封面导出到 PowerPoint 后，插图留在背景里，文字分成了 **10 个独立文本框**。改写这句话只需选中对应的那一行。以后再换课程名、改标题或更正论文出处，也不用重新生图。

### 自动重绘能还原到什么程度？

左边是直接导出的结果，右边是同一张原图经过人工校对和润色后导出的版本。

| 自动重绘后 | 人工润色后 |
| --- | --- |
| [<img src="docs/images/workflow/automatic.png" width="480" alt="未经人工调整的 PPTX，三行中文标题的字重不完全一致">](docs/images/workflow/automatic.png) | [<img src="docs/images/workflow/reviewed.png" width="480" alt="人工润色后导出的同一页，标题和英文排版已统一，正文改用 ¹H NMR">](docs/images/workflow/reviewed.png) |
| [<img src="docs/images/workflow/automatic-english.png" width="480" alt="自动重绘的两行英文分别使用 Montserrat 和 Calibri">](docs/images/workflow/automatic-english.png) | [<img src="docs/images/workflow/reviewed-english.png" width="480" alt="人工统一为 Open Sans 后的两行英文">](docs/images/workflow/reviewed-english.png) |

看下排的英文标题。程序逐行匹配，第一行用了 Montserrat，第二行用了 Calibri，放在一起就显得粗细不一。人工润色时，汇报者把两行统一为 Open Sans，调整了字号和字距，也统一了三行中文标题的字重。

再把原图和未经校对的自动重绘版放大到相同倍数，看看标题里的「形成受限」四个字。

| 原图放大 | 自动重绘后放大 |
| --- | --- |
| [<img src="docs/images/workflow/source-zoom.png" width="480" alt="原图标题中「形成受限」的笔画边缘">](docs/images/workflow/source-zoom.png) | [<img src="docs/images/workflow/automatic-zoom.png" width="480" alt="自动导出后相同位置的四个字，笔画清晰且字形略有变化">](docs/images/workflow/automatic-zoom.png) |

放大图片时，原来的像素会一起放大。换成文本框后，演示软件会重新绘制文字，笔画边缘依然清晰。由于生图模型画出的字未必对应某款现成字体，右图的字形和位置与原图仍有细微差别。

[查看这张封面的生图提示词](docs/image-first.md) · [查看校对过程](docs/examples.md) · [在 Colab 试改课程名](https://colab.research.google.com/github/TonnyRG/AI-Text-Sharpener/blob/main/examples/image-to-pptx.ipynb)

## 从改一行字到整理整份 PPT

### 只重绘需要修改的文字

| 中英文标题 | 图标下的说明 | 谱图旁的文字 |
| --- | --- | --- |
| [![C3aR1 汇报封面](docs/images/cases/cover.jpg)](docs/images/cases/cover.jpg) | [![五组图标和短标签](docs/images/cases/admet.jpg)](docs/images/cases/admet.jpg) | [![核磁共振谱图和中文说明](docs/images/cases/nmr.jpg)](docs/images/cases/nmr.jpg) |

右边这页只需修改谱图旁的说明。导入后用「框选识别」圈住那几行即可，曲线、刻度和图内标注都留在原图里。如果已经识别了整页，也可以框选图内的文字，点击「保留选中原图」。

[![编辑器中选中了表格上方的标题，右侧可修改文字和字体](docs/images/studio.png)](docs/images/studio.png)

这页的表头曾被误读为「37°℃」。在编辑器里删去多余的度数符号，就能改回「37℃」。表头和数值可以单独修改，表格线和底纹仍是背景图的一部分，无法像原生表格那样增删行列。

### 字体匹配和批量排版

**要统一同一级标题，先调好其中一个。** 点击「选择相近字号」，核对本页选中的文字，再勾选要统一的属性。比如只统一字号和字距，保留各自的字体和颜色。

- **换字体。** 最多可比较五个候选字体。也可以指定一款字体，让程序重新匹配字号、字距和位置。
- **突出关键词。** 程序会尝试保留同一行中的不同颜色。在「文字内容」里选中一个词，右键就能单独调整它的字体、大小、粗细和颜色。
- **调整位置和角度。** 识别时会尝试校正相邻文字的轻微偏移和字号差异。文字框可以直接拖动、缩放和旋转，靠近其他文字或页面中心时会自动吸附。多选后可对齐基线、两端对齐、等距分布，或一次把几行倾斜的文字调回水平。
- **排版公式。** 在正文中输入 `\[\mathrm{EC}_{50}\]` 即可排出 EC₅₀。这类简单下标可以随正文一起编辑。分式、矩阵等复杂公式可框选后输入 LaTeX，导出为矢量轮廓。

### 移动文字和修补背景

拖动绿色框可以移动文字。打开「原图修复」，橙色框标出了原字的擦除范围。两者可以独立调整。即使把标题移到页面中央，程序仍会在原来的位置擦字。标题旁有装饰线时，还可以收窄橙色框，避开那条线。

纯色和渐变背景可以自动补全，有纹理的区域可以局部修复。少量残影可用「擦除笔刷」清理。按住对比按钮看原图，松开看重绘效果。误擦时按 Ctrl+Z 即可撤销。

### 批量识别和集中复核

- **批量识别，逐页保存。** 导入多张图片、PDF 或图片式 PPTX 后，可以一次识别整份文稿。工作区自动保存在本机，中途退出后可选择「仅处理未完成页面」继续。重新识别全部页面会替换已有修改，程序会先备份。
- **优先检查容易出错的地方。** 「集中复核」会列出可能识别有误、字距异常、相互重叠或超出页面的文字。点开一项就能定位到对应文字，单独重扫、手动修改或保留原图。
- **调整页序，保留备注。** 可以在任意一页后插入新页，拖动缩略图排序，复制或删除页面。原 PPTX 中的演讲者备注会随页面保留，没有备注的页面不会新增备注。

## 改稿和放映可以各存一份

| 导出格式 | 用途 |
| --- | --- |
| **PPTX · 可编辑文字** | 在 PowerPoint 中继续改稿。文件不嵌入字体，导出后可查看所用字体，方便换电脑前核对。 |
| **PPTX · 矢量轮廓** | 在教室或会议室放映。重绘文字的字形固定，不依赖放映电脑上的字体。要改字需回到工作区。 |
| **SVG / PNG** | 用 SVG 在设计软件中继续处理，或用 PNG 分享整页图片。批量导出时按页码打包为 ZIP。 |

可以单独导出当前页，也可以将全部页面保存为一份 PPTX。两种 PPTX 都保留修复后的背景图，插画、图标和曲线仍是图片。

## 快速开始

桌面版在本机完成文字识别、字体匹配和背景修复，无需上传文件或配置 API Key。上面的 Colab 示例使用公开样张，在云端运行。

**Windows 10 / 11 x64**　从 [Releases](https://github.com/TonnyRG/AI-Text-Sharpener/releases) 下载 `AI-Text-Sharpener-Windows-x64.zip`，完整解压后双击 `Start Studio.cmd`。浏览器会打开编辑器，使用期间请保留启动窗口。

**Linux**　按[下方命令](#linux)安装并启动。

### 用封面试改一次课程名

1. 将 [DNA 封面原图](https://raw.githubusercontent.com/TonnyRG/AI-Text-Sharpener/main/docs/images/dna-cover.png) 保存到电脑，拖入编辑器，点击「识别本页」。
2. 切换到「重绘」，选中左上角的「现代分析测试技术」，在右侧改成「文献精读」。
3. 选择「导出 → 当前页 → PPTX → 可编辑文字」。用 PowerPoint 打开新文件，点击课程名即可继续编辑。

也可以按 Ctrl+V 粘贴截图，或直接导入整份 PPTX。若一页只有一张铺满页面的图片，程序会直接提取原图。含原生文本框、形状或图表的页面会先转为静态图片，原有对象的编辑功能和动画不会保留。这类页面需要另装 LibreOffice Impress，Linux 还需 Poppler。

[使用手册与快捷键](docs/guide.md) · [Windows 安装与常见问题](docs/windows.md) · [更多实际案例](docs/examples.md)

## Linux

需要 Git、Python 3.12（含 venv）、fontconfig、浏览器和所用语言的字体。首次安装需联网。

```bash
git clone https://github.com/TonnyRG/AI-Text-Sharpener.git
cd AI-Text-Sharpener
python3.12 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m ai_text_sharpener.studio
```

[反馈问题](https://github.com/TonnyRG/AI-Text-Sharpener/issues/new/choose) · [贡献指南](CONTRIBUTING.md) · [验证记录](docs/studio-validation.md) · [旧版命令行](docs/legacy-workflow.md) · [Apache 2.0](LICENSE)

[![Tests](https://github.com/TonnyRG/AI-Text-Sharpener/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/TonnyRG/AI-Text-Sharpener/actions/workflows/tests.yml)
