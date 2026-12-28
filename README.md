# LocalOCR

**Currently available for Windows 10 and 11 (x64) only.** The application is named **LocalOCR** in both its window and the system tray.

Select an area of your screen with the mouse to copy text from screenshots, videos, or windows where text cannot normally be selected. Text recognition runs locally. No internet connection is required after installation.

![LocalOCR window with Numeric OCR mode selected](preview-ui.png)

## Getting started

Install [Python 3.12 x64](https://www.python.org/downloads/windows/) with Tcl/Tk and Python Launcher. Download the project using **Code → Download ZIP** and extract it, or clone the repository. Open PowerShell in the project directory and run:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe download_models.py
.\Start.cmd
```

The script downloads two PP-OCRv5 models from [RapidOCR on ModelScope](https://www.modelscope.cn/models/RapidAI/RapidOCR) and verifies the SHA-256 checksum of each file. Together, the models take up approximately 15 MB. Subsequent runs skip files that have already been verified.

After installation, simply open **Start.cmd**. You can enable automatic startup in the system tray when signing in to Windows in the application settings. If you move the project folder, recreate the virtual environment. Disable automatic startup before moving the folder.

## Usage

Select a mode in the application window or by right-clicking the system tray icon. The application remembers your selection.

| Mode | What to select |
| --- | --- |
| **Smart OCR** | Russian and English text. Line breaks and paragraph boundaries are inferred from the text layout. |
| **Code OCR** | A single line containing a username, hash, or code. Preserves letter case and removes spaces. |
| **Numeric OCR** | A phone number, amount, or identifier on a single line. Supports leading zeros, separators, and mixed identifiers. |

| Shortcut | Action |
| --- | --- |
| Ctrl + Alt + T | Select an area and copy the result. If automatic copying is disabled, a review window opens. |
| Ctrl + Alt + R | Select an area and review the result before copying. |
| Esc | Cancel the selection or hide the main window. |
| Enter | Copy the result from the Code OCR or Numeric OCR field. |
| Ctrl + Enter | Copy text from the Smart OCR editor. |

The window's close button hides the application in the system tray. To exit completely, right-click the tray icon and select **Exit** (shown as **Выход** in the Russian interface).

## Accuracy and privacy

For important amounts and identifiers, use **Ctrl + Alt + R**. Compare the recognized text with the original image, paying particular attention to characters such as `O/0`, `I/l/1`, and similar-looking Cyrillic and Latin letters. Select the text line without surrounding buttons, borders, or labels. If recognition fails, the previous clipboard contents remain unchanged.

The application processes images in memory and does not keep a screenshot history. Copied text is placed in the Windows system clipboard, which may have clipboard history and synchronization enabled.

## Verifying the installation

```powershell
.\.venv\Scripts\python.exe -X utf8 test_modes.py
.\.venv\Scripts\python.exe -X utf8 test_ocr.py
```

The first test checks all three modes on light and dark backgrounds. The second reports the number of exact matches and displays recognition errors across different fonts.

Text recognition is powered by [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR), [RapidOCR](https://github.com/RapidAI/RapidOCR) models, and [ONNX Runtime](https://onnxruntime.ai/). The interface uses Tkinter, Pillow, and the Windows API.
