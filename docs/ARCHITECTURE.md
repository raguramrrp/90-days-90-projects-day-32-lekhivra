# LEKHIVRA — System Architecture

## Architectural Layers

LEKHIVRA separates UI rendering (`views/`, `components/`) from OCR & image processing (`ocr/`), business workflows (`services/`), and persistence (`database/`):

```mermaid
flowchart LR
    U[User Browser / Streamlit UI] --> V[views/ 7 Pages + components/]
    V --> S[services/ Document, Batch & Analytics]
    S --> O[ocr/ Loader, OpenCV Preprocessing, Tesseract, Extractor]
    S --> D[database/ SQLAlchemy Models & Repository]
    D --> DB[(SQLite storage/lekhivra.db)]
    O --> FS[(Local Storage: uploads, pages, processed, thumbnails)]
```

## Module Responsibilities

- **`app.py`**: Injects `assets/styles.css`, initializes database/storage, renders shared sidebar (`components/sidebar.py`) and top header (`components/header.py`), and routes across the 7 views.
- **`ocr/document_loader.py`**: Validates upload extension & size, stores original uploads, rasterizes PDFs with `pypdfium2` and TIFFs/images with Pillow, and creates 140px thumbnails.
- **`ocr/preprocessing.py`**: Applies rotation, percentage cropping, grayscale upscaling, Non-Local Means denoising, CLAHE contrast enhancement, minimum-area bounding-box deskewing, and Adaptive/Otsu thresholding.
- **`ocr/line_segmenter.py`**: Suppresses horizontal ruled lines, groups handwritten ink contours per text line, and crops clean RGB line bands top-to-bottom.
- **`ocr/trocr_engine.py`**: Lazily loads and caches `microsoft/trocr-base-handwritten` (`TrOCRProcessor` + `VisionEncoderDecoderModel`) for batched local handwriting decoding.
- **`ocr/engine.py`**: Routes `Handwriting Recognition` to TrOCR + line segmentation (when available) and `Printed Text OCR` / non-English languages to Tesseract v5 LSTM, recording real wall-clock processing duration.
- **`ocr/field_extractor.py`**: Extracts `Name`, `Date`, `Phone`, and `Email` fields deterministically, returning `"Not detected"` when absent.
- **`database/models.py` & `database/repository.py`**: SQLite schema covering `documents`, `document_pages`, `correction_history`, `batch_job_items`, `notifications`, and `app_settings`.
- **`services/`**: Coordinates end-to-end ingestion, OCR processing, batch queues, analytics aggregations, export formatting (TXT, JSON, CSV, MD, PDF), and sample dataset generation.
