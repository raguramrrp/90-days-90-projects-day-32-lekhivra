# LEKHIVRA — Project Overview

## Problem Statement

Students, researchers, administrative teams, and archival organizations regularly handle handwritten lecture notes, scanned intake forms, meeting minutes, and legacy paper records that cannot be searched, indexed, or programmatically parsed.

## Objectives & Intended Users

LEKHIVRA (**AI-Powered Handwritten Document Recognition, Extraction & Intelligence System**) converts scanned handwritten and printed documents (JPG, JPEG, PNG, TIFF, PDF) into searchable, editable, structured digital records on a local workstation without sending private files to external cloud APIs.

**Intended Users:**
- Academic researchers and students digitizing handwritten lecture notes
- Administrative staff processing intake forms and physical records
- Engineers and analysts needing structured entity extraction (`Name`, `Date`, `Phone`, `Email`) and batch OCR workflows

## Scope & MVP Boundaries

- **Included in MVP:**
  - 7-page SaaS workspace built with Streamlit (`Overview`, `Workspace`, `Transcription`, `Archive`, `Batch Processing`, `Analytics`, `Settings`)
  - OpenCV image preprocessing (noise reduction, CLAHE contrast enhancement, skew angle estimation/deskew, adaptive & Otsu thresholding, rotation, cropping)
  - Local Tesseract OCR inference (`Handwriting Recognition` and `Printed Text OCR` modes) with dynamic installed-language discovery
  - Multi-page PDF rasterization via `pypdfium2` and multi-frame TIFF support
  - Side-by-side transcription editor with paragraph editing, unified diff comparison, audit-logged correction history, and structured field extraction
  - SQLite persistence (`SQLAlchemy`), search/filter/sort/pagination in Archive, sequential Batch Processing queue with retry, real-data Plotly analytics, and TXT/JSON/CSV/MD/PDF exports
- **Out of Scope for MVP:**
  - Cloud object storage or multi-tenant authentication
  - Custom GPU-hosted TrOCR / LLM training pipelines (local Tesseract v5 LSTM is used as the zero-cost reproducible inference engine)
