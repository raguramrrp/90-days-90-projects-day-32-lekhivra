# LEKHIVRA — Development Notes

## Design Decisions & Trade-Offs

1. **Views Directory (`views/`) vs Streamlit `pages/`**:
   - Streamlit automatically injects a built-in multipage sidebar list when a `pages/` directory exists next to `app.py`. Placing page modules in `views/` and setting `showSidebarNavigation = false` in `.streamlit/config.toml` preserves LEKHIVRA's custom 7-item sidebar navigation cleanly.
2. **Local Tesseract + OpenCV Pipeline**:
   - Chosen over cloud OCR APIs or heavy multi-GB PyTorch/TrOCR downloads so the project runs completely offline on Windows with zero API keys, zero cost, and deterministic behavior on Python 3.14.
   - `pypdfium2` handles PDF rasterization natively without requiring external Poppler binaries on Windows.
3. **Honest Metrics & Ground-Truth Discipline**:
   - OCR confidence and model accuracy are never fabricated. Average processing time, job counts, correction counts, and period deltas are computed strictly from persisted SQLite timestamps and durations.
   - Supported languages in the UI are queried dynamically from Tesseract's `tessdata` folder (`pytesseract.get_languages()`), ensuring only actually installed models are offered.
4. **Centralized Theme (`assets/styles.css`)**:
   - All colour tokens, borders, rounded corners, and responsive media queries (`1440px`, `1366px`, `1024px`, `768px`, `390px`) live in `assets/styles.css`. No inline gradients, purple accents, or emoji icons are used.
