# AI Text Sharpener · Windows 便携版

适用于 Windows 10 和 Windows 11 的 64 位 Intel 或 AMD 电脑。程序通过浏览器显示编辑界面，文字识别、字体匹配和背景修复都在本机完成。

## 首次启动

1. 从 [GitHub Releases](https://github.com/TonnyRG/AI-Text-Sharpener/releases) 下载 `AI-Text-Sharpener-Windows-x64.zip`。预览版未签名，可用同页的 `.sha256` 文件核对下载结果。
2. 将整个压缩包解压到有写入权限的文件夹，例如 `D:\Apps`。启动脚本依赖同目录下的 `runtime` 文件夹，请将两者放在一起。
3. 双击 `Start Studio.cmd`。首次启动时程序会读取本机字体，随后自动打开浏览器。如果程序已经运行，再次双击即可重新打开编辑器。

编辑期间请保留启动窗口。退出时，等页面显示「已保存」后再关闭启动窗口。

## 导出第一份可编辑的 PPTX

1. 拖入一张图片，或按 Ctrl+V 粘贴截图。点击「识别本页」。
2. 切换到「重绘」，选中文字框，修改其中一行。需要保留图内标注时，可选中对应的文字框并点击「保留原图」。
3. 选择「导出 → PPTX → 可编辑文字」，指定保存位置。用 PowerPoint 打开新文件，检查刚才修改的文字是否可以单独编辑。

处理整份 PDF 或图片式 PPTX 时，可用「批量识别」。已有校对结果时，选择「仅处理未完成页面」可以保留已完成的页面。

## 常见问题

### 需要安装哪些软件？

便携包已包含 Python、Node.js、RapidOCR 和 PDF 渲染组件。处理图片、PDF 和图片式 PPTX 无需安装 Office。需要排版公式时可以手动输入 LaTeX，普通扫描只识别文字。

### 为什么有些 PPTX 需要 LibreOffice？

含有多个形状、图表或独立文本框的页面需要先转成静态图片。程序会调用本机的 LibreOffice Impress 完成转换。如果不方便安装，也可以在 PowerPoint 中将这类页面另存为 PNG 后导入。

### 换电脑后字体为什么变了？

可编辑 PPTX 记录字体名称，未嵌入字体文件。导出后，展开文本框数量即可查看使用的字体。在另一台电脑上安装相同的字体，或者另存一份「矢量轮廓」版用于放映。轮廓版保留字形，后续改字需要回到原工作区。

如果中文在识别后仍保留为图片，请先检查系统是否安装了支持中文的字体。安装新字体后需要重启程序。

### 启动时报 DLL 加载错误怎么办？

请检查启动脚本和 `runtime` 文件夹是否已完整解压。如果仍然报错，检查 [Microsoft Visual C++ x64 运行库](https://aka.ms/vs/17/release/vc_redist.x64.exe)是否已安装。

## 升级与备份

工作区和偏好设置保存在 `%LOCALAPPDATA%\ai-text-sharpener`，与程序目录分开。升级前关闭旧版，备份该目录，再将新版解压到新文件夹并启动。删除旧版程序目录不会删除工作区。

## English

On Windows 10 or 11 x64, extract the full ZIP to a writable folder. Keep `Start Studio.cmd` next to the `runtime` folder. Double-click the script and leave the console open while editing. The Chinese interface opens in your browser. Files are processed locally.

Drag in an image, choose **识别本页** to recognize the text and select **重绘** to review it. Choose **导出 → PPTX → 可编辑文字** to export editable text boxes. For a multi-page PDF or image-based PPTX, use **批量识别**. Slides containing charts or separate shapes require LibreOffice Impress.

The editable file refers to fonts installed on your computer. To preserve the lettering on a computer without those fonts, export a separate copy as outlines (**矢量轮廓**).

Wait for **已保存** before closing the console. Back up `%LOCALAPPDATA%\ai-text-sharpener` before upgrading. Extract the new version to a separate folder. This preview is unsigned. Verify the ZIP against the SHA-256 file on the same release page.
