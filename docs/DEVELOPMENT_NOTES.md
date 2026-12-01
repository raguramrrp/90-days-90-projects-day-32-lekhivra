# LEKHIVRA — Development Notes

## Design Decisions & Trade-Offs

1. **Views Directory (`views/`) vs Streamlit `pages/`**:
   - Streamlit automatically injects a built-in multipage sidebar list when a `pages/` directory exists next to `app.py`. Placing page modules in `views/` and setting `showSidebarNavigation = false` in `.streamlit/config.toml` preserves LEKHIVRA's custom 7-item sidebar navigation cleanly.
2. **Hybrid Local OCR Pipeline (TrOCR + Tesseract + OpenCV)**:
   - Printed-text OCR engines like Tesseract struggle on cursive handwriting, whereas `microsoft/trocr-base-handwritten` is a Vision-Encoder–Text-Decoder Transformer trained specifically on handwritten lines.
   - LEKHIVRA pairs OpenCV horizontal line segmentation (filtering out ruled notebook lines and preserving anti-aliased pen strokes) with batched local TrOCR inference for `Handwriting Recognition`, while using Tesseract v5 LSTM for `Printed Text OCR` and additional `tessdata` languages.
   - `pypdfium2` handles PDF rasterization natively without requiring external Poppler binaries on Windows.
3. **Honest Metrics & Ground-Truth Discipline**:
   - OCR confidence and model accuracy are never fabricated. Average processing time, job counts, correction counts, and period deltas are computed strictly from persisted SQLite timestamps and durations.
   - Supported languages in the UI are queried dynamically from Tesseract's `tessdata` folder (`pytesseract.get_languages()`), ensuring only actually installed models are offered.
4. **Centralized Theme (`assets/styles.css`)**:
   - All colour tokens, borders, rounded corners, and responsive media queries (`1440px`, `1366px`, `1024px`, `768px`, `390px`) live in `assets/styles.css`. No inline gradients, purple accents, or emoji icons are used.
