# LEKHIVRA — AI-Powered Handwritten Document Recognition, Extraction & Intelligence System

> **From handwritten pages to searchable, structured digital information.**

LEKHIVRA is a local-first, privacy-focused document intelligence platform built with **Streamlit**, **OpenCV**, **Microsoft TrOCR (`microsoft/trocr-base-handwritten`)**, **Tesseract OCR (v5 LSTM)**, **PyPDFium2**, **Plotly**, and **SQLite**. It converts scanned handwritten notes, cursive forms, meeting minutes, and multi-page PDF documents into editable transcriptions with structured field extraction, revision audit trails, batch processing, and real-time operational analytics.

---

## 1. Problem Statement & Motivation

Handwritten lecture notes, physical registration forms, field inspection sheets, and meeting minutes remain locked inside static image scans and PDFs. Manual re-typing is slow and error-prone, while uploading sensitive notes to third-party cloud OCR APIs introduces privacy concerns and recurring API costs.

LEKHIVRA solves this by combining **adaptive OpenCV document preprocessing**, **local LSTM OCR inference**, **human-in-the-loop transcription editing with diff tracking**, and **SQLite-backed archival search** inside a clean SaaS interface.

## 2. Objectives & Intended Users

- **Students & Researchers:** Digitize handwritten lecture notes and academic handouts into searchable Markdown, TXT, or PDF files.
- **Administrative & Operations Teams:** Process intake forms and extract key fields (`Name`, `Date`, `Phone`, `Email`) locally.
- **Data & Software Engineers:** Inspect preprocessing effects (`Original` vs `Processed`), manage multi-document batch queues, and maintain a complete correction history.

## 3. Key Features

- **7-Page Coherent Workspace Shell:** Fixed sidebar navigation (`Overview`, `Workspace`, `Transcription`, `Archive`, `Batch Processing`, `Analytics`, `Settings`), compact top header with global search, live notifications popover, and profile menu.
- **Real OpenCV Preprocessing Pipeline:** Grayscale upscaling, Non-Local Means denoising, CLAHE contrast enhancement, contour-based skew estimation & deskewing, adaptive Gaussian & Otsu thresholding, 90° rotation, and percentage region cropping.
- **Multi-Format Document Ingestion:** Supports `JPG`, `JPEG`, `PNG`, `TIFF` (including multi-frame TIFF), and multi-page `PDF` via `pypdfium2`.
- **Dual-Engine Local Recognition:** Uses **OpenCV horizontal line segmentation + Microsoft TrOCR (`microsoft/trocr-base-handwritten`)** via PyTorch/Transformers for cursive and natural handwriting recognition, and **Tesseract OCR v5** for printed text and multilingual `tessdata` packs.
- **Side-by-Side Transcription Editor:** Synchronized page viewer paired with editable transcriptions, read-only original AI output, unified diff comparison, timestamped correction history, and automatic structured entity extraction (`Name`, `Date`, `Phone`, `Email`).
- **Archive & Batch Processing:** Searchable, filterable, sortable, paginated document repository plus sequential multi-file batch queue with retry and failure removal.
- **Database-Backed Analytics & Exports:** Plotly charts built strictly from persisted SQLite metrics (no fabricated accuracy or hard-coded numbers) and multi-format exports (`TXT`, `JSON`, `CSV`, `MD`, `PDF`).

## 4. Screenshots

| Overview Dashboard | Document Workspace |
|---|---|
| ![LEKHIVRA Overview](screenshots/01_overview.png) | ![LEKHIVRA Workspace](screenshots/02_workspace.png) |

| Transcription Editor | Document Archive |
|---|---|
| ![LEKHIVRA Transcription](screenshots/03_transcription.png) | ![LEKHIVRA Archive](screenshots/04_archive.png) |

| Batch Processing | Document Analytics |
|---|---|
| ![LEKHIVRA Batch](screenshots/05_batch_processing.png) | ![LEKHIVRA Analytics](screenshots/06_analytics.png) |

| Settings | Mobile Responsive (390px) |
|---|---|
| ![LEKHIVRA Settings](screenshots/07_settings.png) | ![LEKHIVRA Mobile](screenshots/08_mobile_390px.png) |

## 5. Architecture Overview

```mermaid
flowchart LR
    UI["Streamlit UI (views/ & components/)"] --> Services["services/ (Document, Batch, Analytics, Sample Data)"]
    Services --> OCR["ocr/ (Loader, OpenCV Preprocessing, Tesseract Engine, Extractor)"]
    Services --> Repo["database/ (SQLAlchemy Models & Repository)"]
    Repo --> DB[("SQLite storage/lekhivra.db")]
    OCR --> Storage["Local Storage (uploads, pages, processed, thumbnails)"]
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for detailed module responsibilities.

## 6. Technology Stack

- **Frontend / App Framework:** Streamlit, Plotly, Custom CSS Theme (`assets/styles.css`)
- **Image Preprocessing & PDF Rendering:** OpenCV (`opencv-python-headless`), Pillow, `pypdfium2`, `pdfplumber`
- **OCR & Handwriting AI:** Microsoft TrOCR (`microsoft/trocr-base-handwritten` via PyTorch & Hugging Face `transformers`), Tesseract OCR v5 (`pytesseract`)
- **Persistence & Reporting:** SQLAlchemy + SQLite, Pandas, NumPy, ReportLab
- **Testing:** `pytest`, `streamlit.testing.v1.AppTest`

## 7. Project Directory Structure

```text
90-days-90-projects-day-32-lekhivra/
├── app.py
├── requirements.txt
├── pyproject.toml
├── .env.example
├── .gitignore
├── .streamlit/config.toml
├── setup.bat / run.bat / test.bat
├── QUICKSTART.md
├── DEMO_SCRIPT.md
├── assets/
│   ├── logo.svg
│   └── styles.css
├── config/
│   └── settings.py
├── components/
│   ├── charts.py
│   ├── document_viewer.py
│   ├── header.py
│   ├── icons.py
│   ├── metric_cards.py
│   ├── sidebar.py
│   ├── status_badge.py
│   └── uploader.py
├── database/
│   ├── models.py
│   └── repository.py
├── ocr/
│   ├── document_loader.py
│   ├── engine.py
│   ├── field_extractor.py
│   └── preprocessing.py
├── services/
│   ├── analytics_service.py
│   ├── batch_service.py
│   ├── document_service.py
│   └── sample_data.py
├── views/
│   ├── analytics.py
│   ├── archive.py
│   ├── batch_processing.py
│   ├── overview.py
│   ├── settings.py
│   ├── transcription.py
│   └── workspace.py
├── data/
│   ├── README.md
│   └── samples/
├── docs/
├── screenshots/
└── tests/
```

## 8. Prerequisites

- **OS:** Windows 10 / 11 (or Linux/macOS via equivalent Python commands)
- **Python:** 3.11+ (verified on Python 3.14.7)
- **Tesseract OCR:** v5.x installed at `C:\Program Files\Tesseract-OCR\tesseract.exe` (or on `PATH`)

## 9. Step-by-Step Windows Installation

```bat
git clone <your-repo-url>
cd 90-days-90-projects-day-32-lekhivra
setup.bat
```

See [QUICKSTART.md](QUICKSTART.md) for manual PowerShell commands.

## 10. Quick Start Commands

```bat
run.bat
```

Open **http://localhost:8501** in your browser. Click **View Demo** on the Overview Welcome Banner to generate and run OCR on the 4 built-in sample documents immediately.

## 11. Environment Variables & `.env.example`

Copy `.env.example` to `.env` (done automatically by `setup.bat`):

- `LEKHIVRA_DB_PATH` — Path to SQLite database (default: `storage/lekhivra.db`)
- `LEKHIVRA_STORAGE_DIR` — Runtime directory for uploads/pages/thumbnails (default: `storage`)
- `LEKHIVRA_MAX_UPLOAD_MB` — Maximum upload size in MB (default: `20`)
- `TESSERACT_CMD` — Optional explicit path to `tesseract.exe`
- `LEKHIVRA_AUTO_SEED_DEMO` — `false` by default (keeps empty workspace until user uploads or clicks **View Demo**)

## 12. Dataset & Sample Data Setup

The sample documents in `data/samples/` (`Handwritten_Notes_IAM_01.png`, `Handwritten_Meeting_IAM_02.jpg`, `Handwritten_Essay_IAM_03.png`, `Handwritten_Manuscript_IAM.pdf`) contain authentic human pen-on-paper handwritten scans sourced from the **IAM Handwriting Database** (`Teklia/IAM-line` test split). See [data/README.md](data/README.md) for attribution and details.

## 13. Example Usage

1. Upload `Handwritten_Notes_IAM_01.png` (or any photo/PDF of handwritten notes) in **Workspace** with mode `Handwriting Recognition` and engine `Auto (TrOCR Handwriting + Tesseract Printed)`.
2. Toggle **Original** vs **Processed** to verify deskew and contrast enhancement.
3. Click **Start Recognition** → open **Transcription Editor** → review/edit the line-by-line TrOCR output side-by-side with the handwritten scan and export as `JSON`, `TXT`, `CSV`, `MD`, or `PDF`.

## 14. Testing Instructions & Status

```bat
test.bat
```

Covers unit tests (preprocessing, structured field extraction), integration tests (SQLite CRUD/search/pagination, batch processing, multi-format exports, real Tesseract OCR on images and multi-page PDFs), and Streamlit `AppTest` UI checks across all 7 pages.

## 15. Known Limitations

- Handwriting recognition accuracy depends on scan contrast, ink legibility, and local Tesseract LSTM language models (`eng` installed by default; adding `tam.traineddata` enables Tamil recognition).
- Very dense or highly cursive handwriting may require manual cleanup in the **Transcription Editor**.
- Model accuracy percentage is intentionally not displayed unless paired with ground-truth text.

## 16. Troubleshooting

See [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) for solutions to Tesseract path detection, language packs, and preprocessing presets.

## 17. Security & Privacy Considerations

- **100% Local Processing:** Uploaded files, rendered pages, SQLite database records, and OCR inference remain exclusively on the local machine.
- **No Secrets Committed:** `.env` and `storage/` runtime artifacts are excluded via `.gitignore`.
- **Confirmation Guards:** Destructive operations (document deletion, clearing history, purging all stored files) require explicit confirmation.

## 18. Future Enhancements

- Optional local TrOCR / PaddleOCR pluggable backend for cursive manuscript recognition
- Table structure extraction for grid-based handwritten ledgers
- Batch ZIP export for entire archive queries

## 19. Learning Outcomes

- Designing a multi-page, cohesive SaaS UI in Streamlit without breaking session state
- Building a modular OpenCV + Tesseract document preprocessing and PDF rasterization pipeline
- Auditing manual corrections with SQLite history tracking and unified diffs

## 20. Relevant Technical Skills & Keywords

`Python`, `Streamlit`, `OpenCV`, `Tesseract OCR`, `Computer Vision`, `Document Intelligence`, `PyPDFium2`, `SQLAlchemy`, `SQLite`, `Plotly`, `Pytest`, `Responsive UI/UX`, `Windows Automation`

## 21. License & Attribution

Released under the [MIT License](LICENSE). Built as Day 32 of the **90 Days – 90 Projects Challenge**.
