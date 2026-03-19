"""CLI entry point for fast invoice extraction."""
import os
import sys
import json
import time
from pathlib import Path

from ocr_extract import extract_text_from_pdf
from fields_extract import extract_fields
from excel_writer import write_to_excel


def scan_pdfs(folder: str) -> list[str]:
    pdfs = sorted(Path(folder).rglob("*.pdf")) + sorted(Path(folder).rglob("*.PDF"))
    return list(dict.fromkeys(str(p) for p in pdfs))


def main():
    if len(sys.argv) < 2:
        print("Usage: python main.py <folder_path> [output.xlsx]")
        print("       python web   # launch web GUI")
        sys.exit(1)

    if sys.argv[1] == "web":
        from web_gui import main as web_main
        web_main()
        return

    folder = sys.argv[1]
    output = sys.argv[2] if len(sys.argv) > 2 else "invoice_summary.xlsx"

    if not os.path.isdir(folder):
        print(f"Not a valid directory: {folder}")
        sys.exit(1)

    pdf_files = scan_pdfs(folder)
    if not pdf_files:
        print(f"No PDF files found in: {folder}")
        sys.exit(1)

    print(f"Found {len(pdf_files)} PDF file(s)\n")

    t0 = time.time()
    results = []

    for i, pdf_path in enumerate(pdf_files, 1):
        filename = os.path.basename(pdf_path)
        country = Path(pdf_path).parent.name  # Use parent folder name as country
        print(f"[{i}/{len(pdf_files)}] {filename}", end=" ... ")

        try:
            text = extract_text_from_pdf(pdf_path, pages=1)
            if not text.strip():
                print("no text")
                results.append({"filename": filename, "country": country, "_error": "No text"})
                continue

            info = extract_fields(text)
            info["filename"] = filename
            info["country"] = country
            results.append(info)
            print(f"{info.get('amount', '?')} {info.get('currency', '?')}")
        except Exception as e:
            print(f"ERROR: {e}")
            results.append({"filename": filename, "country": country, "_error": str(e)})

    elapsed = time.time() - t0
    write_to_excel(results, output)

    json_path = output.rsplit(".", 1)[0] + ".json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    success = sum(1 for r in results if "_error" not in r)
    print(f"\nDone: {success}/{len(results)} succeeded in {elapsed:.1f}s")


if __name__ == "__main__":
    main()
