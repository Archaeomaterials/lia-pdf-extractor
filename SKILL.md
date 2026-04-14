---
name: lia-pdf-extractor
description: "Extract lead isotope analysis (LIA) data from academic PDFs into a structured CSV file matching the pbisodb database schema. Trigger when user asks to: extract lead isotope data from a paper, process LIA tables from PDF, convert Pb isotope ratios to CSV, or extract provenance study data."
---

# LIA PDF Extractor

Extract lead isotope data from academic PDFs → structured CSV.

This is a **local-only** tool. It produces a CSV file; uploading to a database is handled separately.

## Dependencies

```bash
pip install PyMuPDF  # PDF text extraction
pip install pyobjc-framework-Vision pyobjc-framework-Quartz  # macOS OCR (scanned PDFs)
```

## Output CSV Format

The CSV matches the [pbisodb sample schema](#sample-field-reference). Columns:

```
lab_no,original_no,site_name,province,city_county,object_type,material,period,sample_type,pb206_204,pb207_204,pb208_204,notes
```

All text fields use **Chinese** (site_name, object_type, period, etc.) unless the original paper only provides English.

## Workflow

### Step 1: Extract text from PDF

**Always extract text first, then read the text — never read PDF pages as images (too token-expensive).**

Try PyMuPDF first (works for most journal articles):
```python
import fitz
doc = fitz.open("paper.pdf")
for page in doc:
    print(page.get_text())
```

If text is empty or garbled (scanned PDF), use macOS native OCR:
```bash
python scripts/pdf_to_text_macos.py paper.pdf -o paper_text.txt
# Or specific pages only:
python scripts/pdf_to_text_macos.py paper.pdf -o table_pages.txt --pages 8-10
```

The macOS OCR script uses the Vision framework with Chinese (simplified + traditional) + English recognition.

### Step 2: Identify tables & extract data

Read the extracted text. Identify:
- **Reference info**: author(s), year, title, journal, DOI → record separately
- **Data tables**: Look for Pb isotope ratio columns

Common column header patterns:
- `²⁰⁶Pb/²⁰⁴Pb` or `206Pb/204Pb` or `206/204`
- `²⁰⁷Pb/²⁰⁴Pb` or `207Pb/204Pb` or `207/204`
- `²⁰⁸Pb/²⁰⁴Pb` or `208Pb/204Pb` or `208/204`
- Sometimes as `/²⁰⁶Pb` ratios: `207Pb/206Pb`, `208Pb/206Pb` — see [Ratio Conversion](#ratio-conversion)

### Step 3: Build the CSV

For each data table, extract rows following the rules below. Write to CSV:

```bash
# Example output filename: Author_Year_LIA.csv
# e.g. Wu_2024_LIA.csv
```

#### Extraction rules

1. **Required fields**: `pb206_204`, `pb207_204`, `pb208_204` must all be present and numeric. Skip rows missing any.

2. **Range validation** (flag but include):
   - `pb206_204`: 15–25
   - `pb207_204`: 14.8–16.2
   - `pb208_204`: 35–43

3. **material** mapping: `青铜` → `bronze`, `铅` → `lead`, `铜` → `copper`, `锡` → `tin`, `矿石/矿样` → `ore`, `炉渣` → `slag`, `铅锭` → `lead ingot`, `钱币` → `coin`

4. **sample_type** mapping: `器物/遗物` → `artefact`, `矿石` → `ore`, `炉渣` → `slag`, `锍/冰铜` → `matte`, `钱币` → `coin`

5. **period** normalization: Use standard Chinese period names: `二里头`, `二里岗`, `商代晚期`, `西周早期`, `西周中期`, `西周晚期`, `春秋早期`, `春秋中期`, `春秋晚期`, `战国`, `秦`, `西汉`, `东汉`, etc.

6. **site_name**: Keep original Chinese name (e.g. `辛店`, `殷墟`, `盘龙城`).

7. **object_type**: Use Chinese (e.g. `鼎`, `爵`, `戈`, `矛`, `锛`, `镞`). If English only, keep English.

### Step 4: Review with user

Before finalizing, show:
- Total sample count
- Reference info (author, year, title)
- First 5 rows as a table
- Any flagged issues (out-of-range values, missing fields, ratio conversions done)
- Ask for confirmation or corrections

### Step 5: Save CSV

```bash
# Save alongside the PDF, named Author_Year_LIA.csv
```

Also create a small metadata file `Author_Year_LIA_meta.json`:
```json
{
  "source_file": "paper.pdf",
  "short_cite": "Wu et al. (2024)",
  "full_citation": "Wu, X., et al., 2024. Title. Journal, vol(issue), pages.",
  "doi": "10.1234/example",
  "sample_count": 74,
  "extraction_date": "2026-04-14",
  "notes": ""
}
```

This metadata file is needed if the CSV is later uploaded to pbisodb.

## Ratio Conversion

If the paper reports `/²⁰⁶Pb` ratios instead of `/²⁰⁴Pb`:

**Case A** — Paper gives `²⁰⁶Pb/²⁰⁴Pb` + `²⁰⁷Pb/²⁰⁶Pb` + `²⁰⁸Pb/²⁰⁶Pb`:
```
pb207_204 = (207/206) × (206/204)
pb208_204 = (208/206) × (206/204)
```

**Case B** — Paper gives only `/²⁰⁶Pb` ratios without `²⁰⁶Pb/²⁰⁴Pb`:
- **Do not convert**. Flag for manual review. Note in `notes` column.

## Common Table Formats

**Format A — Chinese journal (考古学报, 文物, etc.)**:
```
| 编号 | 器物名称 | 出土地点 | 年代 | ²⁰⁶Pb/²⁰⁴Pb | ²⁰⁷Pb/²⁰⁴Pb | ²⁰⁸Pb/²⁰⁴Pb |
```

**Format B — English journal (JAS, Archaeometry, etc.)**:
```
| Sample | Object | Site | Period | 206Pb/204Pb | 207Pb/204Pb | 208Pb/204Pb | 207Pb/206Pb | 208Pb/206Pb |
```

**Format C — Only `/²⁰⁶Pb` ratios**:
```
| Sample | 207Pb/206Pb | 208Pb/206Pb | 206Pb/204Pb |
```
→ Convert if 206/204 is given; otherwise flag.

**Format D — Supplementary tables spanning multiple pages**:
Concatenate pages before parsing. Watch for repeated headers.

## Common OCR Issues

| Issue | Fix |
|-------|-----|
| Pb200 → Pb208 | OCR misreads superscript 8 as 0 |
| P6208 → Pb208 | OCR misreads Pb as P6 |
| Pb20 → Pb204 | OCR drops last digit |
| Pb202 → Pb207 | OCR misreads 7 as 2 |
| Column swap | Always verify 207/206 cross-check (should be 0.7–1.0) |
| Fragmented table | CNKI PDFs often break tables across columns |

## Sample Field Reference

| Field | Type | Description | Examples |
|-------|------|-------------|----------|
| lab_no | str | Laboratory number | USTB-001, PKU-Pb-123 |
| original_no | str | Excavation/catalog number | M3:12, H5:7, T1②:3 |
| site_name | str | Site name (Chinese) | 殷墟, 盘龙城, 辛店 |
| province | str | Province (Chinese) | 河南, 湖北, 陕西 |
| city_county | str | City/county (Chinese) | 安阳市, 黄陂区 |
| object_type | str | Object type (Chinese) | 鼎, 簋, 爵, 戈, 镞, 铜块 |
| material | str | Material (English) | bronze, lead, copper, ore, slag |
| period | str | Period (Chinese) | 二里头, 商代晚期, 西周, 春秋 |
| sample_type | str | Sample type (English) | artefact, ore, slag, coin |
| pb206_204 | float | ²⁰⁶Pb/²⁰⁴Pb | 15–25 |
| pb207_204 | float | ²⁰⁷Pb/²⁰⁴Pb | 14.8–16.2 |
| pb208_204 | float | ²⁰⁸Pb/²⁰⁴Pb | 35–43 |
| notes | str | Any remarks | "ratio converted from /206" |
