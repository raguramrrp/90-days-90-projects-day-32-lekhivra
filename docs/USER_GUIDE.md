# LEKHIVRA — User Guide

## 1. Overview Dashboard
- Click **View Demo** on the Welcome Banner to generate and process 4 realistic sample documents (3 handwritten-style notes/forms and 1 multi-page PDF report).
- Click **Upload Document** to open the upload dialog, select a file (`JPG`, `JPEG`, `PNG`, `TIFF`, `PDF`), assign a category, and optionally run OCR immediately.
- Use the **Document Analytics** range selector (`Last 7 Days` / `Last 30 Days`) to view real processed vs. corrected document counts.

## 2. Document Workspace
- Select an existing document or expand **Upload New Document** to ingest a file.
- Use the preview toolbar (**Prev / Next**, **Zoom +/-**, **Rotate -90°/+90°**, **Crop Region**, and **Original / Processed** toggle) to inspect pages.
- Choose **Recognition Mode** (`Handwriting Recognition` or `Printed Text OCR`), an installed **Language**, and a **Preprocessing Preset** (`Handwritten Notes`, `Printed Document`, `Faded Document`, `Low-Light Image`, or `Custom`).
- Toggle individual OpenCV filters and click **Start Recognition**.

## 3. Transcription Editor
- Inspect the scanned page side-by-side with the **Corrected Transcription** editor.
- Switch to **Original AI Output** or **Compare AI vs Corrected** to inspect a unified diff.
- Click **Save Changes** or **Save Correction** to persist edits, log a timestamped entry in **Correction History**, and re-extract structured fields (`Name`, `Date`, `Phone`, `Email`).
- Click **Export** in the header bar to download `.txt`, `.json`, `.csv`, `.md`, or `.pdf`.

## 4. Document Archive
- Filter stored documents by global search, category, OCR status, uploaded date window, and sort order with pagination.
- Open any record in **Workspace**, jump to **Transcription**, download its export, trigger **Reprocess OCR**, or confirm deletion.

## 5. Batch Processing
- Select multiple files, configure engine/mode/language/preset/category, and click **Start Batch**.
- Monitor queue status (`Queued`, `Processing`, `Completed`, `Completed with warnings`, `Failed`) and retry or remove failed items.

## 6. Analytics & Settings
- **Analytics**: Filter by Last 7/30/90 days or custom date range to inspect processing trends, category distribution, status breakdown, duration per document, and correction activity.
- **Settings**: Configure defaults, view Tesseract diagnostics and storage usage, update user profile, and perform confirmation-guarded history clearing or document deletion.
