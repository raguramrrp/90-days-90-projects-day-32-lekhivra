# LEKHIVRA Sample Dataset Documentation

## Origin & Attribution

The sample documents in `data/samples/` contain **authentic human pen-on-paper handwriting** sourced from the **IAM Handwriting Database** (`Teklia/IAM-line` test split via Hugging Face Datasets Server), plus a multi-page handwritten PDF compiled from those real handwritten pages.

- **Dataset:** IAM Handwriting Database (`Teklia/IAM-line` test split)
- **Original Source:** Research Group on Computer Vision and Artificial Intelligence (FKI), University of Bern (non-commercial research / demonstration use)

## Included Files

| Filename | Format | Pages | Category | Description |
|---|---|---|---|---|
| `Handwritten_Notes_IAM_01.png` | PNG | 1 | Academic Notes | 6 genuine human handwritten lines from IAM test split |
| `Handwritten_Meeting_IAM_02.jpg` | JPG | 1 | Meeting Notes | 6 genuine human handwritten lines (multi-writer IAM scans) |
| `Handwritten_Essay_IAM_03.png` | PNG | 1 | Letters | 6 genuine human handwritten lines from IAM test split |
| `Handwritten_Manuscript_IAM.pdf` | PDF | 2 | Reports | 2-page PDF containing real scanned human handwritten pages |

## Demo Loading

Click **View Demo** on the **Overview** page or run:

```powershell
.\.venv\Scripts\python.exe -c "from services.sample_data import load_demo_dataset; print(load_demo_dataset())"
```
