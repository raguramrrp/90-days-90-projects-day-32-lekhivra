# LEKHIVRA — Troubleshooting

## 1. "Tesseract OCR executable was not found"
- Verify Tesseract is installed at `C:\Program Files\Tesseract-OCR\tesseract.exe` or is on your system `PATH`.
- Alternatively, copy `.env.example` to `.env` and set:
  ```env
  TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe
  ```

## 2. Only English (`eng`) appears in the Language dropdown
- LEKHIVRA intentionally displays only languages actually present in Tesseract's `tessdata` directory.
- To enable Tamil (`tam`) or other languages, download `tam.traineddata` from the official Tesseract `tessdata_fast` or `tessdata_best` repository and place it inside `C:\Program Files\Tesseract-OCR\tessdata\`, then restart LEKHIVRA.

## 3. Poor OCR results on faint or skewed handwritten scans
- Open **Workspace**, choose the **Faded Document** or **Low-Light Image** preset, ensure **Noise Reduction**, **Deskew**, **Contrast Enhancement**, and **Image Thresholding** are enabled, toggle the **Processed** layer to inspect the thresholded strokes, and click **Start Recognition**.

## 4. `setup.bat` fails during pip install
- Ensure Python 3.11+ is installed and network access to PyPI is available, then re-run `setup.bat`.
