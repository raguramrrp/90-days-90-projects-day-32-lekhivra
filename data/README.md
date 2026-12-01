# LEKHIVRA Sample Dataset Documentation

## Origin & Generation

The sample files stored in `data/samples/` are **locally generated synthetic handwritten-style and printed test documents** produced deterministically by `services/sample_data.py` using Pillow (`Segoe Print` handwriting-style font on ruled paper texture with slight skew/noise) and ReportLab (multi-page PDF).

No private, copyrighted, or external third-party documents are included.

## Included Files

| Filename | Format | Pages | Category | Purpose |
|---|---|---|---|---|
| `Lecture_Notes_AI_Systems.png` | PNG | 1 | Academic Notes | Ruled-paper handwriting-style (`Segoe Print`) ML lecture note with email & phone |
| `Intake_Registration_Form.png` | PNG | 1 | Forms | Cursive handwriting (`Segoe Script`) intake form with Applicant Name, Date, Phone, Email |
| `Sprint_Review_Minutes.jpg` | JPG | 1 | Meeting Notes | Slightly skewed cursive (`Segoe Script`) meeting minutes for deskew & TrOCR testing |
| `Field_Inspection_Summary.pdf` | PDF | 2 | Reports | Multi-page printed PDF report rendered via `pypdfium2` |

## Regeneration

Run:

```powershell
.\.venv\Scripts\python.exe -c "from services.sample_data import generate_sample_files; generate_sample_files()"
```
