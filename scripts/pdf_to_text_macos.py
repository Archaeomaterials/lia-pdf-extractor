#!/usr/bin/env python3
"""Convert PDF pages to text using macOS native Vision OCR.

No external dependencies — uses built-in macOS Vision framework via pyobjc.
Supports Chinese (simplified + traditional) and English.

Usage:
    python pdf_to_text_macos.py input.pdf -o output.txt
    python pdf_to_text_macos.py input.pdf -o output.txt --pages 8-10
    python pdf_to_text_macos.py input.pdf -o output.json --json

Requires: macOS 10.15+ and pyobjc-framework-Vision
    pip install pyobjc-framework-Vision pyobjc-framework-Quartz
"""

import argparse
import json
import sys
from pathlib import Path

import Quartz
import Vision
from Foundation import NSURL


def pdf_page_to_cgimage(pdf_path: str, page_num: int, dpi: int = 300):
    """Render a PDF page to CGImage at specified DPI."""
    url = NSURL.fileURLWithPath_(pdf_path)
    pdf_doc = Quartz.CGPDFDocumentCreateWithURL(url)
    if not pdf_doc:
        return None

    page = Quartz.CGPDFDocumentGetPage(pdf_doc, page_num)
    if not page:
        return None

    page_rect = Quartz.CGPDFPageGetBoxRect(page, Quartz.kCGPDFMediaBox)
    scale = dpi / 72.0
    w = int(page_rect.size.width * scale)
    h = int(page_rect.size.height * scale)

    cs = Quartz.CGColorSpaceCreateDeviceRGB()
    ctx = Quartz.CGBitmapContextCreate(
        None, w, h, 8, w * 4, cs,
        Quartz.kCGImageAlphaPremultipliedLast
    )

    Quartz.CGContextSetRGBFillColor(ctx, 1, 1, 1, 1)
    Quartz.CGContextFillRect(ctx, ((0, 0), (w, h)))
    Quartz.CGContextScaleCTM(ctx, scale, scale)
    Quartz.CGContextDrawPDFPage(ctx, page)

    image = Quartz.CGBitmapContextCreateImage(ctx)
    return image


def ocr_cgimage(cgimage, languages=None):
    """Run Vision OCR on a CGImage. Returns recognized text."""
    if languages is None:
        languages = ["zh-Hans", "zh-Hant", "en"]

    request = Vision.VNRecognizeTextRequest.alloc().init()
    request.setRecognitionLevel_(Vision.VNRequestTextRecognitionLevelAccurate)
    request.setRecognitionLanguages_(languages)
    request.setUsesLanguageCorrection_(True)

    handler = Vision.VNImageRequestHandler.alloc().initWithCGImage_options_(
        cgimage, {}
    )
    success = handler.performRequests_error_([request], None)

    if not success[0]:
        return ""

    results = request.results()
    if not results:
        return ""

    lines = []
    for obs in results:
        candidate = obs.topCandidates_(1)
        if candidate:
            lines.append(candidate[0].string())

    return "\n".join(lines)


def get_pdf_page_count(pdf_path: str) -> int:
    url = NSURL.fileURLWithPath_(pdf_path)
    pdf_doc = Quartz.CGPDFDocumentCreateWithURL(url)
    if not pdf_doc:
        return 0
    return Quartz.CGPDFDocumentGetNumberOfPages(pdf_doc)


def parse_page_range(spec: str, total: int) -> list:
    """Parse page range like '1-5' or '3,5,8-10'."""
    pages = []
    for part in spec.split(","):
        if "-" in part:
            a, b = part.split("-", 1)
            pages.extend(range(int(a), int(b) + 1))
        else:
            pages.append(int(part))
    return [p for p in pages if 1 <= p <= total]


def main():
    parser = argparse.ArgumentParser(description="PDF to text via macOS Vision OCR")
    parser.add_argument("pdf", help="Input PDF file")
    parser.add_argument("-o", "--output", required=True, help="Output file (.txt or .json)")
    parser.add_argument("--pages", help="Page range (e.g. '1-5' or '3,8-10'). Default: all")
    parser.add_argument("--dpi", type=int, default=300, help="Render DPI (default: 300)")
    parser.add_argument("--json", action="store_true", help="Output as JSON with per-page text")
    args = parser.parse_args()

    pdf_path = str(Path(args.pdf).resolve())
    total = get_pdf_page_count(pdf_path)
    if total == 0:
        print("Error: cannot open PDF or zero pages", file=sys.stderr)
        sys.exit(1)

    if args.pages:
        pages = parse_page_range(args.pages, total)
    else:
        pages = list(range(1, total + 1))

    print(f"PDF: {Path(args.pdf).name} ({total} pages)")
    print(f"Processing pages: {pages[0]}-{pages[-1]} ({len(pages)} pages) at {args.dpi} DPI")

    results = []
    for p in pages:
        sys.stdout.write(f"\r  Page {p}/{pages[-1]}...")
        sys.stdout.flush()
        cgimage = pdf_page_to_cgimage(pdf_path, p, args.dpi)
        if cgimage:
            text = ocr_cgimage(cgimage)
            results.append({"page": p, "text": text})
        else:
            results.append({"page": p, "text": ""})

    print(f"\r  Done — {len(results)} pages processed.")

    output_path = Path(args.output)
    if args.json or output_path.suffix == ".json":
        output_path.write_text(
            json.dumps(results, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    else:
        full_text = "\n\n".join(
            f"--- Page {r['page']} ---\n{r['text']}" for r in results
        )
        output_path.write_text(full_text, encoding="utf-8")

    total_chars = sum(len(r["text"]) for r in results)
    print(f"Output: {output_path} ({total_chars} chars)")


if __name__ == "__main__":
    main()
