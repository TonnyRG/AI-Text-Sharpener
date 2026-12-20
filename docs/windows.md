# Windows 便携版 · Windows x64 preview

适用于 64 位 Windows 10 / 11（Intel 或 AMD）。请完整解压到可写的短路径，例如 D:\Apps。保留 runtime 文件夹，双击 Start Studio.cmd。首次启动需要读取本机字体，请等浏览器打开。再次双击会打开已运行的 Studio。退出前等待保存完成，然后关闭启动窗口。

1. 拖入图片、PDF 或图片式 PPTX，也可以按 Ctrl+V 粘贴截图。选择「识别本页」或「批量识别」。
2. 切到「重绘」，点击文字框即可改字。要保留图标或谱图，选中相应区域并选择「保留原图」。
3. 选择「导出 → PPTX → 可编辑文字」，在本机或其他盘选择文件夹。导出完成后可展开查看文本框数量和所用字体。换机后字体可能被替换。需要固定字形时可导出矢量轮廓。

## 环境与数据

- 无需单独安装 Python、Node.js、Office 或字体管理工具。包含 RapidOCR 模型及手动输入 LaTeX 的排版组件。未包含图片公式识别模型。
- 文字重绘使用 Windows 已安装的字体。若中文保持原图，请先检查系统是否已安装支持中文的字体，然后重新启动程序。
- 从 0.5.0 起，PDF 渲染组件已内置。含多个形状、图表等对象的复杂 PPTX 仍需另装 LibreOffice Impress。旧版 0.4.0 处理复杂 PPTX 还需要 Poppler。也可先在 PowerPoint 中将幻灯片另存为 PNG 后导入。
- 若出现 DLL 加载错误，请检查 Microsoft Visual C++ x64 运行库。官方下载 https://aka.ms/vs/17/release/vc_redist.x64.exe
- 工作区和偏好保存在 %LOCALAPPDATA%\ai-text-sharpener，升级前可在关闭程序后备份该目录。删除解压目录不会删除工作区。
- 预览版没有代码签名。请从官方仓库获取压缩包，并核对同页的 SHA-256 校验文件。

## English

Extract the entire ZIP to a short writable path on Windows 10 or 11 x64. Double-click Start Studio.cmd. Keep the console open while editing. Launching again opens the running instance. Wait for saves to finish before closing the console.

The Chinese interface uses installed fonts. Drop in a PNG, PDF or image-based PPTX, choose 识别本页 for OCR, then 导出 → PPTX → 可编辑文字 for editable PowerPoint text boxes. Complex slides need LibreOffice Impress. Version 0.5.0 includes PDFium. Older 0.4.0 builds also require Poppler for complex slides. Manual LaTeX typesetting is bundled. Formula image recognition is not included.

Projects stay in %LOCALAPPDATA%\ai-text-sharpener. This preview is unsigned. Compare the archive with the SHA-256 file from the same release.

https://github.com/TonnyRG/AI-Text-Sharpener
