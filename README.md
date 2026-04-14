# LIA PDF Extractor

Extract lead isotope analysis (LIA) data from academic PDFs into structured CSV files.

Designed for archaeometric provenance studies — reads Pb isotope ratio tables (²⁰⁶Pb/²⁰⁴Pb, ²⁰⁷Pb/²⁰⁴Pb, ²⁰⁸Pb/²⁰⁴Pb) from Chinese and English academic papers and outputs a clean CSV matching standard database schemas.

## Features

- Extracts text from PDFs (PyMuPDF) with macOS OCR fallback (Vision framework)
- Handles common table formats from Chinese (考古学报, 文物) and English (JAS, Archaeometry) journals
- Automatic ratio conversion (²⁰⁷Pb/²⁰⁶Pb → ²⁰⁷Pb/²⁰⁴Pb when ²⁰⁶Pb/²⁰⁴Pb is given)
- Range validation and common OCR error detection
- Outputs CSV + metadata JSON

## Installation

```bash
pip install PyMuPDF
# macOS only (for scanned PDFs):
pip install pyobjc-framework-Vision pyobjc-framework-Quartz
```

## Usage

### 1. Extract text from PDF

```python
import fitz
doc = fitz.open("paper.pdf")
for page in doc:
    print(page.get_text())
```

For scanned PDFs on macOS:
```bash
python scripts/pdf_to_text_macos.py paper.pdf -o output.txt
python scripts/pdf_to_text_macos.py paper.pdf -o tables.txt --pages 8-10
```

### 2. Extract data (with an LLM agent or manually)

Follow the extraction rules in `SKILL.md` to identify tables and structure the data.

### 3. Output format

CSV columns: `lab_no,original_no,site_name,province,city_county,object_type,material,period,sample_type,pb206_204,pb207_204,pb208_204,notes`

Example:
```csv
lab_no,original_no,site_name,province,city_county,object_type,material,period,sample_type,pb206_204,pb207_204,pb208_204,notes
XD-38,2016M26∶2,辛店,河南,安阳,爵,bronze,殷墟二期,artefact,22.055,16.167,42.761,
XD-65,2016M26∶4,辛店,河南,安阳,戈,bronze,殷墟二期,artefact,19.809,15.804,40.215,
```

A companion `_meta.json` file stores reference metadata (author, year, title, DOI).

## License

MIT
