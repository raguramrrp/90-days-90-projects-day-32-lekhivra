# LEKHIVRA — Testing Documentation

## Test Suite Coverage

| File | Scope |
|---|---|
| `tests/test_preprocessing.py` | OpenCV preprocessing pipeline, rotation, percentage cropping |
| `tests/test_field_extractor.py` | Regex/heuristic extraction of Name, Date, Phone, Email and `"Not detected"` fallbacks |
| `tests/test_database.py` | SQLite CRUD, search, filters, sorting, pagination, correction history, settings, deletion |
| `tests/test_ocr_and_services.py` | File validation, image & multi-page PDF rasterization, real Tesseract OCR execution |
| `tests/test_export_and_batch.py` | TXT/JSON/CSV/MD/PDF exports, batch queue execution, retry/remove, analytics queries |
| `tests/test_ui_apptest.py` | Streamlit `AppTest` navigation across all 7 pages, View Demo flow, global search |

## Running Tests

```bat
test.bat
```

Or directly via pytest:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```
