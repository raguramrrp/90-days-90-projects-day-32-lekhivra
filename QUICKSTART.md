# LEKHIVRA Quick Start Guide (Windows)

## 1. Prerequisites

- **Python 3.11+** (tested on Python 3.14)
- **Tesseract OCR 5.x** installed at `C:\Program Files\Tesseract-OCR\tesseract.exe` (or added to `PATH`, or configured via `TESSERACT_CMD` in `.env`)

## 2. One-Command Setup

```bat
setup.bat
```

## 3. Manual Setup (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -c "from database.models import init_db; from services.sample_data import generate_sample_files; init_db(); generate_sample_files()"
```

## 4. Launch the Application

```bat
run.bat
```

Or manually:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py --server.port 8501
```

Open **http://localhost:8501** in your browser.

## 5. Run Automated Tests

```bat
test.bat
```
